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


    async def test_live_challenge_cannot_be_overwritten(self):
        challenge=self.relay.challenge("desk")
        proof=self.r.proof(challenge)
        self.assertEqual(self.relay.challenge("desk"),challenge)
        self.r.accept_session(self.relay.open("desk",proof))

    async def test_revocation_cancels_active_local_action(self):
        from laap.agi.realtime_fabric import Capability
        await self.online()
        original=self.rt.adapters["desk",TEXT_CAP]
        entered=asyncio.Event()
        async def slow(params):
            entered.set()
            await asyncio.sleep(10)
        self.rt.adapters["desk",TEXT_CAP]=Capability(original.validate,slow,
                                                   original.verify,original.current_version)
        lease=self.lease()
        task=asyncio.create_task(self.relay.execute_local(lease.id,"desk"))
        await asyncio.wait_for(entered.wait(),1)
        self.relay.revoke("desk")
        with self.assertRaises(asyncio.CancelledError):
            await task
        self.assertIn("desk",self.rt.paused)
        self.assertFalse(self.rt.grants)
        self.assertTrue(self.j.unresolved("desk"))
        self.assertEqual(self.pad.snapshot().text,"")

    async def test_late_heartbeat_fences_old_control(self):
        await self.online()
        lease=self.lease()
        self.now[0]+=6
        await self.client.heartbeat()
        self.assertIsNotNone(self.relay.presence("desk"))
        self.assertIn("desk",self.rt.paused)
        self.assertEqual((await self.relay.execute_local(lease.id,"desk")).status,"denied")


class TLSRelayTests(unittest.IsolatedAsyncioTestCase):
    async def test_verified_tls_and_plaintext_denial(self):
        import ssl
        import ipaddress
        import aiohttp
        from aiohttp import web
        from datetime import datetime,timedelta,timezone
        from cryptography import x509
        from cryptography.x509.oid import NameOID
        from cryptography.hazmat.primitives import hashes,serialization
        from cryptography.hazmat.primitives.asymmetric import ec,ed25519
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            tlskey=ec.generate_private_key(ec.SECP256R1())
            name=x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,"LAAP relay test")])
            now=datetime.now(timezone.utc)
            cert=(x509.CertificateBuilder().subject_name(name).issuer_name(name)
                .public_key(tlskey.public_key()).serial_number(x509.random_serial_number())
                .not_valid_before(now-timedelta(minutes=1)).not_valid_after(now+timedelta(days=1))
                .add_extension(x509.SubjectAlternativeName([x509.IPAddress(ipaddress.ip_address("127.0.0.1"))]),False)
                .add_extension(x509.BasicConstraints(ca=True,path_length=None),True)
                .sign(tlskey,hashes.SHA256()))
            cp,kp=p/"cert.pem",p/"key.pem"
            cp.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
            kp.write_bytes(tlskey.private_bytes(serialization.Encoding.PEM,
                serialization.PrivateFormat.PKCS8,serialization.NoEncryption()))
            server=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            server.load_cert_chain(cp,kp)
            client_context=ssl.create_default_context(cafile=str(cp))
            root,device=ed25519.Ed25519PrivateKey.generate(),ed25519.Ed25519PrivateKey.generate()
            a=Authority(":memory:","agent",root)
            ledger=StreamLedger(":memory:","agent")
            a.enroll("desk",export_public(device.public_key()))
            r=Replica(":memory:","agent","desk",export_public(root.public_key()),device)
            relay=Relay(a,ledger)
            runner=web.AppRunner(create_app(relay))
            await runner.setup()
            try:
                secure=web.TCPSite(runner,"127.0.0.1",0,ssl_context=server)
                plain=web.TCPSite(runner,"127.0.0.1",0)
                await secure.start()
                await plain.start()
                port=secure._server.sockets[0].getsockname()[1]
                plain_port=plain._server.sockets[0].getsockname()[1]
                async with aiohttp.ClientSession(trust_env=False,
                        connector=aiohttp.TCPConnector(ssl=client_context)) as http:
                    client=BodyClient(r,http,f"https://127.0.0.1:{port}")
                    await client.connect()
                    await client.heartbeat()
                    self.assertIsNotNone(relay.presence("desk"))
                    self.assertEqual(await client.pull(),(0,"0"*64))
                    async with http.post(f"http://127.0.0.1:{plain_port}/v1/body/desk/challenge",
                                         json={}) as response:
                        self.assertEqual(response.status,403)
                async with aiohttp.ClientSession(trust_env=False) as http:
                    with self.assertRaises(aiohttp.ClientConnectorCertificateError):
                        await BodyClient(r,http,f"https://127.0.0.1:{port}").connect()
            finally:
                await runner.cleanup()
                r.close()
                ledger.close()
                a.close()
