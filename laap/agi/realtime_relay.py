"""V7.3c Neural Relay: signed read transport and host-local action gate.

No network endpoint can enroll, grant, execute or resume. All methods use one
trusted asyncio loop. Remote bodies can read historical metadata and report
liveness, not submit commands. TLS is required except explicit loopback tests.
"""
from __future__ import annotations

import asyncio
import ipaddress
import math
import time
from dataclasses import dataclass

from laap.agi.realtime_replication import (
    Authority, Replica, AuthError, exact, sign, verify, public_key, now_int, token,
)
from laap.agi.realtime_sac import canonical, ident, arguments
from laap.agi.realtime_gateway import parse_json
from laap.agi.realtime_continuity import digest, StreamLedger
from laap.agi.realtime_fabric import Runtime, Action, Receipt


MAX_REQUEST=16384
MAX_RESPONSE=1500000


@dataclass(frozen=True,slots=True)
class Presence:
    body: str
    session: str
    epoch: int
    expires: int
    seen: float


@dataclass(frozen=True,slots=True)
class Lease:
    id: str
    body: str
    session: str
    session_epoch: int
    control_epoch: int
    capability: str
    state_ref: str
    params_json: str
    deadline: float

    def summary(self):
        return {"body":self.body,"capability":self.capability,
                "arguments":arguments(self.params_json),"state_ref":self.state_ref,
                "control_epoch":self.control_epoch,"deadline":self.deadline}


class Relay:
    """Trusted brain-side service; local administrative methods are not routes."""
    def __init__(self,authority:Authority,ledger:StreamLedger, runtime:Runtime|None=None,
                 *, heartbeat_timeout=5.0, clock=time.monotonic):
        if authority.identity!=ledger.identity or not 1<=heartbeat_timeout<=30:
            raise ValueError("invalid relay configuration")
        self.authority,self.ledger,self.runtime=authority,ledger,runtime
        self.clock=clock
        self.heartbeat_timeout=heartbeat_timeout
        self._presence={}
        self._leases={}
        self._active={}
        self._closed=False

    def _row(self,body):
        return self.authority.db.execute(
            "SELECT public,epoch,revoked,session,expires,counter FROM cs_body WHERE body=?",
            (body,)).fetchone()

    def presence(self,body):
        p=self._presence.get(body)
        row=self._row(body)
        if (self._closed or p is None or row is None or row[2]
                or (row[3],row[1],row[4])!=(p.session,p.epoch,p.expires)
                or now_int(self.authority.clock)>=p.expires
                or self.clock()-p.seen>=self.heartbeat_timeout):
            return None
        return p

    def inventory(self):
        """Local metadata only; capability names come from trusted runtime."""
        return tuple({"body":body,"online":self.presence(body) is not None,
                      "revoked":bool(revoked),
                      "capabilities":sorted(name for b,name in self.runtime.adapters if b==body)
                      if self.runtime else []}
                     for body,revoked in self.authority.db.execute(
                         "SELECT body,revoked FROM cs_body ORDER BY body"))

    def challenge(self,body):
        self._ensure_open()
        return self.authority.challenge(body)

    def open(self,body,proof):
        self._ensure_open()
        packet=self.authority.open(body,proof)
        # Replacing a read session invalidates any local control lease.
        self._fence(body)
        self._presence.pop(body,None)
        return packet

    def pull(self,body,request):
        self._ensure_open()
        return self.authority.batch(body,request,self.ledger)

    def heartbeat(self,body,packet):
        self._ensure_open()
        row=self._row(body)
        stamp=now_int(self.authority.clock)
        if not row or row[2] or not row[3] or stamp>=row[4]:
            raise AuthError("session unavailable")
        obj=exact(verify(public_key(row[0]),packet),
                  "type identity body session epoch counter nonce")
        if (obj["type"]!="body.heartbeat" or obj["identity"]!=self.authority.identity
                or obj["body"]!=body or obj["session"]!=row[3]
                or type(obj["epoch"]) is not int or obj["epoch"]!=row[1]
                or type(obj["counter"]) is not int or obj["counter"]!=row[5]+1
                or obj["counter"]>=2**53):
            raise AuthError("invalid heartbeat")
        ident(obj["nonce"])
        response=sign(self.authority.root_key,{**obj,"type":"body.heartbeat.ack",
                     "expires":min(row[4],stamp+10)})
        with self.authority.db:
            changed=self.authority.db.execute("UPDATE cs_body SET counter=? WHERE body=? "
                "AND epoch=? AND session=? AND counter=? AND revoked=0",
                (obj["counter"],body,row[1],row[3],row[5]))
            if changed.rowcount!=1:
                raise AuthError("session changed")
        # A late heartbeat cannot silently extend an already lost lease.
        if body in self._presence and self.presence(body) is None:
            self._fence(body)
        self._presence[body]=Presence(body,row[3],row[1],row[4],self.clock())
        return response

    def _ensure_open(self):
        if self._closed:
            raise AuthError("relay closed")

    def _fence(self,body):
        had=body in self._leases or body in self._active
        self._leases.pop(body,None)
        if (had and self.runtime and body in self.runtime.epochs
                and body not in self.runtime.paused):
            self.runtime.takeover(body)

    def sweep(self):
        """Host calls periodically; expiry is also checked at dispatch."""
        for body in tuple(set(self._presence)|set(self._leases)|set(self._active)):
            if self.presence(body) is None:
                self._fence(body)
                self._presence.pop(body,None)
                continue
            lease=self._leases.get(body) or self._active.get(body)
            if lease and self.clock()>=lease.deadline:
                self._fence(body)

    def end(self,body):
        try:
            self.authority.end(body)
        finally:
            self._fence(body)
            self._presence.pop(body,None)

    def revoke(self,body):
        try:
            self.authority.revoke(body)
        finally:
            self._fence(body)
            self._presence.pop(body,None)

    def takeover(self,body):
        """Local operator emergency pause, independent of read session."""
        self._leases.pop(body,None)
        if self.runtime and body in self.runtime.epochs:
            self.runtime.takeover(body)

    def close(self):
        self._closed=True
        failures=[]
        for body in tuple(set(self._leases)|set(self._active)):
            try:
                self._fence(body)
            except Exception:
                failures.append(body)
        self._presence.clear()
        if failures:
            raise RuntimeError("relay shutdown fencing failed")

    def authorize_local(self,body,capability,params,version,*,ttl=2):
        """Host ONLY, after human review of exact local effect.

        No device-supplied capability manifest or arguments. This is a gate for
        a registered brain-side adapter, NOT a remote actuator command.
        """
        self._ensure_open()
        p=self.presence(body)
        rt=self.runtime
        if (p is None or rt is None or type(ttl) not in (int,float)
                or not math.isfinite(ttl) or not 0<ttl<=5
                or body in self._leases or body in self._active
                or body in rt.paused or body in rt.active
                or body not in rt.epochs or rt.journal.unresolved(body)
                or (body,capability) not in rt.adapters
                or any(b==body for b,_ in rt.grants)):
            raise AuthError("local control unavailable")
        if type(version) is not str or not 0<len(version)<=512:
            raise AuthError("invalid resource version")
        cap=rt.adapters[body,capability]
        raw=canonical(params)
        if (cap.current_version is None or cap.current_version()!=version
                or cap.validate(arguments(raw)) is not True):
            raise AuthError("local effect validation failed")
        lease=Lease(token(),body,p.session,p.epoch,rt.epochs[body],capability,
                    version,raw,self.clock()+min(ttl,self.heartbeat_timeout-(self.clock()-p.seen),
                                                p.expires-now_int(self.authority.clock)))
        if lease.deadline<=self.clock():
            raise AuthError("session expired")
        self._leases[body]=lease
        return lease

    async def execute_local(self,lease_id,body):
        """Consume once before await; runtime still owns effect journal."""
        lease=self._leases.get(body)
        if lease is None or lease.id!=lease_id:
            return Receipt("","denied","no matching local lease")
        self._leases.pop(body)
        p=self.presence(body)
        rt=self.runtime
        remaining=lease.deadline-self.clock()
        if (p is None or (p.session,p.epoch)!=(lease.session,lease.session_epoch)
                or remaining<=0 or rt.epochs.get(body)!=lease.control_epoch
                or body in rt.paused or body in rt.active or rt.locks[body].locked()
                or any(b==body for b,_ in rt.grants)):
            return Receipt("","denied","lease stale or body busy")
        key=(body,lease.capability)
        cap=rt.adapters.get(key)
        try:
            if cap is None or cap.current_version is None or cap.current_version()!=lease.state_ref:
                raise ValueError
        except Exception:
            return Receipt("","denied","resource changed or unavailable")
        self._active[body]=lease
        granted=False
        try:
            frame=rt.observe(body,rt.last_sequence.get(body,-1)+1,lease.state_ref)
            action=Action.from_frame(frame,lease.capability,arguments(lease.params_json),ttl=remaining)
            rt.grant(body,lease.capability,remaining)
            granted=True
            return await rt.dispatch(action)
        finally:
            if granted:
                rt.grants.pop(key,None)
            self._active.pop(body,None)


class BodyClient:
    """Client of the read-only relay. Caller owns pinned replica and HTTP session."""
    def __init__(self,replica:Replica,http,base_url,*,allow_loopback_http=False):
        from urllib.parse import urlsplit
        u=urlsplit(base_url)
        if (u.username or u.password or u.query or u.fragment or u.path not in ("","/")
                or not u.hostname):
            raise ValueError("invalid relay origin")
        if u.scheme!="https":
            try:
                local=ipaddress.ip_address(u.hostname).is_loopback
            except ValueError:
                local=False
            if u.scheme!="http" or not local or allow_loopback_http is not True:
                raise ValueError("HTTPS required")
        self.replica,self.http,self.url=replica,http,base_url.rstrip("/")
        self.lock=asyncio.Lock()

    async def _post(self,route,packet):
        async with asyncio.timeout(5):
            async with self.http.post(self.url+"/v1/body/"+self.replica.body+"/"+route,
                    json=packet,allow_redirects=False) as response:
                if response.status!=200:
                    raise AuthError("relay denied request")
                data=bytearray()
                async for chunk in response.content.iter_chunked(16384):
                    data.extend(chunk)
                    if len(data)>MAX_RESPONSE:
                        raise AuthError("relay response too large")
                return parse_json(bytes(data))

    def _invalidate(self):
        self.replica.session=None
        self.replica.pending=None
        self.replica.pending_challenge=None

    async def connect(self):
        async with self.lock:
            self._invalidate()
            try:
                challenge=await self._post("challenge",{})
                proof=self.replica.proof(challenge)
                self.replica.accept_session(await self._post("open",proof))
            except BaseException:
                self._invalidate()
                raise

    async def pull(self,limit=32):
        async with self.lock:
            try:
                request=self.replica.request(limit)
                return self.replica.accept(await self._post("pull",request))
            except BaseException:
                self._invalidate()
                raise

    async def heartbeat(self):
        async with self.lock:
            r=self.replica
            if r.session is None or r.pending or now_int(r.clock)>=r.session.expires:
                raise AuthError("session unavailable")
            obj={"type":"body.heartbeat","identity":r.identity,"body":r.body,
                 "session":r.session.id,"epoch":r.session.epoch,
                 "counter":r.counter+1,"nonce":token()}
            try:
                ack=exact(verify(r.root_key,await self._post("heartbeat",sign(r.device_key,obj))),
                          "type identity body session epoch counter nonce expires")
                expires=ack.pop("expires")
                stamp=now_int(r.clock)
                if (ack!={**obj,"type":"body.heartbeat.ack"} or type(expires) is not int
                        or not stamp<expires<=min(r.session.expires,stamp+10)):
                    raise AuthError("invalid heartbeat acknowledgment")
                r.counter=obj["counter"]
            except BaseException:
                self._invalidate()
                raise


def create_app(relay:Relay,*,allow_loopback_http=False):
    """aiohttp app. TLS required; explicit test mode only for loopback peer.

    A global token bucket bounds expensive crypto requests. No forwarded
    headers are trusted. Use an external authenticated edge for public use.
    """
    from aiohttp import web
    tokens=32.0
    last=time.monotonic()
    active=0

    @web.middleware
    async def boundary(request,handler):
        nonlocal tokens,last,active
        if not request.secure:
            try:
                local=ipaddress.ip_address(request.remote or "").is_loopback
            except ValueError:
                local=False
            if not local or allow_loopback_http is not True:
                return web.json_response({"error":"denied"},status=403)
        stamp=time.monotonic()
        tokens=min(32.0,tokens+(stamp-last)*16)
        last=stamp
        if tokens<1 or active>=16:
            return web.json_response({"error":"busy"},status=429)
        tokens-=1
        active+=1
        try:
            async with asyncio.timeout(5):
                return await handler(request)
        except (ValueError,TypeError,KeyError,OverflowError,RecursionError):
            return web.json_response({"error":"denied"},status=400)
        except TimeoutError:
            return web.json_response({"error":"timeout"},status=408)
        finally:
            active-=1

    app=web.Application(client_max_size=MAX_REQUEST,middlewares=[boundary])
    async def route(request):
        body=ident(request.match_info["body"])
        op=request.match_info["op"]
        data=await request.read()
        if len(data)>MAX_REQUEST:
            raise ValueError("oversized request")
        obj=parse_json(data)
        if op=="challenge":
            if obj!={}:
                raise ValueError("invalid challenge request")
            result=relay.challenge(body)
        elif op=="open":
            result=relay.open(body,obj)
        elif op=="pull":
            result=relay.pull(body,obj)
        elif op=="heartbeat":
            result=relay.heartbeat(body,obj)
        else:
            raise web.HTTPNotFound()
        return web.json_response(result,headers={"Cache-Control":"no-store"})
    app.router.add_post("/v1/body/{body}/{op:challenge|open|pull|heartbeat}",route)

    async def watchdog(app):
        async def run():
            try:
                while True:
                    await asyncio.sleep(.1)
                    relay.sweep()
            except asyncio.CancelledError:
                raise
            except Exception:
                # Watchdog failure closes admission instead of continuing
                # to advertise a healthy control plane.
                relay.close()
                raise
        task=asyncio.create_task(run())
        try:
            yield
        finally:
            task.cancel()
            await asyncio.gather(task,return_exceptions=True)
            relay.close()
    app.cleanup_ctx.append(watchdog)
    return app
