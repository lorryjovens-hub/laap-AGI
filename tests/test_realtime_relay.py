import asyncio
import tempfile
import unittest
from pathlib import Path

from laap.agi.realtime_continuity import StreamLedger,digest
from laap.agi.realtime_replication import Authority,Replica,AuthError,export_public
from laap.agi.realtime_relay import Relay,BodyClient,create_app
from laap.agi.realtime_fabric import Runtime,Journal
from laap.agi.realtime_desktop import Scratchpad,TEXT_CAP,surface_capability


class RelayTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        import aiohttp
        from aiohttp import web
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
        self.tmp=tempfile.TemporaryDirectory()
        path=Path(self.tmp.name)
        root,device=Ed25519PrivateKey.generate(),Ed25519PrivateKey.generate()
        self.a=Authority(str(path/"authority"),"agent",root)
        self.a.enroll("desk",export_public(device.public_key()))
        self.l=StreamLedger(str(path/"ledger"),"agent")
        self.l.append("a","memory.reference","memory",
            {"namespace":"episodic","ref":"a","content_digest":digest("a")})
        self.r=Replica(str(path/"replica"),"agent","desk",export_public(root.public_key()),device)
        self.j=Journal(":memory:")
        self.rt=Runtime(self.j)
        self.rt.register_body("desk")
        self.pad=Scratchpad()
        self.rt.register("desk",TEXT_CAP,surface_capability(self.pad,TEXT_CAP))
        self.now=[10.]
        self.relay=Relay(self.a,self.l,self.rt,clock=lambda:self.now[0])
        self.runner=web.AppRunner(create_app(self.relay,allow_loopback_http=True))
        await self.runner.setup()
        site=web.TCPSite(self.runner,"127.0.0.1",0)
        await site.start()
        self.url="http://127.0.0.1:"+str(site._server.sockets[0].getsockname()[1])
        self.http=aiohttp.ClientSession(trust_env=False)
        self.client=BodyClient(self.r,self.http,self.url,allow_loopback_http=True)

    async def asyncTearDown(self):
        await self.http.close()
        await self.runner.cleanup()
        self.j.close()
        self.r.close()
        self.l.close()
        self.a.close()
        self.tmp.cleanup()

    async def online(self):
        await self.client.connect()
        await self.client.heartbeat()

    def lease(self):
        version=self.pad.snapshot().version
        return self.relay.authorize_local("desk",TEXT_CAP,{"version":version,"value":"hello"},version)

    async def test_real_network_read_and_heartbeat(self):
        await self.client.connect()
        self.assertIsNone(self.relay.presence("desk"))
        self.assertEqual(await self.client.pull(),(1,self.l.snapshot().head))
        await self.client.heartbeat()
        self.assertTrue(self.relay.inventory()[0]["online"])
        self.assertEqual(self.r.counter,2)
        self.assertFalse(self.rt.grants)
        self.assertEqual(self.pad.snapshot().text,"")

    async def test_host_local_lease_one_use(self):
        await self.online()
        lease=self.lease()
        self.assertFalse(self.rt.grants)
        result=await self.relay.execute_local(lease.id,"desk")
        self.assertEqual(result.status,"verified")
        self.assertEqual(self.pad.snapshot().text,"hello")
        self.assertEqual((await self.relay.execute_local(lease.id,"desk")).status,"denied")
        self.assertFalse(self.rt.grants)

    async def test_expiry_and_offline_fence(self):
        await self.online()
        lease=self.lease()
        self.now[0]+=6
        self.relay.sweep()
        self.assertIsNone(self.relay.presence("desk"))
        self.assertIn("desk",self.rt.paused)
        self.assertEqual((await self.relay.execute_local(lease.id,"desk")).status,"denied")

    async def test_reconnect_fences_lease(self):
        await self.online()
        lease=self.lease()
        await self.client.connect()
        self.assertIn("desk",self.rt.paused)
        self.assertEqual((await self.relay.execute_local(lease.id,"desk")).status,"denied")
        await self.client.heartbeat()
        with self.assertRaises(AuthError):
            self.lease()

    async def test_revocation_and_no_network_execution_route(self):
        await self.online()
        lease=self.lease()
        async with self.http.post(self.url+"/v1/body/desk/execute",json={"lease":lease.id}) as res:
            self.assertEqual(res.status,404)
        self.relay.revoke("desk")
        with self.assertRaises(AuthError):
            await self.client.heartbeat()
        self.assertIsNone(self.r.session)
        self.assertIn("desk",self.rt.paused)
        self.assertEqual(self.pad.snapshot().text,"")

    async def test_resource_change_denies_lease(self):
        await self.online()
        lease=self.lease()
        self.pad.set_user_value(TEXT_CAP,"manual")
        self.assertEqual((await self.relay.execute_local(lease.id,"desk")).status,"denied")
        self.assertEqual(self.pad.snapshot().text,"manual")

    async def test_https_required(self):
        with self.assertRaises(ValueError):
            BodyClient(self.r,self.http,self.url)
        with self.assertRaises(ValueError):
            BodyClient(self.r,self.http,"http://example.org",allow_loopback_http=True)

    async def test_invalid_requests_and_size(self):
        async with self.http.post(self.url+"/v1/body/desk/open",json={"bad":1}) as res:
            self.assertEqual(res.status,400)
        async with self.http.post(self.url+"/v1/body/desk/open",data=b"x"*20000) as res:
            self.assertEqual(res.status,413)
