"""Account-scoped CSF and authoritative memory access; no global Brain API mount."""
from __future__ import annotations

import asyncio
from dataclasses import asdict

from aiohttp import web

from laap_brain.csf_stream import StreamError, CsfJournal, VerifiedBody
from laap_brain.csf_runtime import MemoryRevision


class TenantAccess:
    """Trusted registry supplies the ONE canonical journal per tenant and brain.

    memory_lookup(account, device, revision, reference) must query the existing
    authoritative tenant-filtered memory store, never a global singleton.
    No second memory database or unrestricted search is created.
    """
    def __init__(self, identity, journal_for, memory_lookup):
        self.identity = identity
        self.journal_for = journal_for
        self.memory_lookup = memory_lookup

    def _account_journal(self, account):
        try:
            j = self.journal_for(account)
        except KeyError:
            raise StreamError("tenant_unavailable") from None
        if not isinstance(j, CsfJournal) or (j.owner, j.brain) != (
                account.account_id, account.brain_id):
            raise StreamError("authority_mismatch")
        return j

    def _journal(self, device):
        j = self._account_journal(device.account)
        if device.epoch != j.epoch:
            raise StreamError("device_rebind_required")
        return j

    def invite(self, session, scopes):
        account = self.identity.account(session)
        j = self._account_journal(account)
        # Confirm journal is active before issuing an enrollment for this epoch.
        j.read(VerifiedBody(account.account_id, account.brain_id, "coordinator"),
               epoch=j.epoch, limit=1)
        return self.identity.invite(session, scopes, epoch=j.epoch)

    def binding(self, token):
        device = self.identity.verify_device(token, "csf.read")
        j = self._journal(device)
        j.read(device.claim(), epoch=j.epoch, limit=1)
        if self.identity.verify_device(token, "csf.read") != device:
            raise StreamError("unauthorized")
        return {"brain_id": j.brain, "epoch": j.epoch, "body_id": device.body_id,
                "shouldDispatchAction": False}

    def read(self, token, *, epoch, after_seq=0, limit=32):
        device = self.identity.verify_device(token, "csf.read")
        page = self._journal(device).read(device.claim(), epoch=epoch,
                                         after_seq=after_seq, limit=limit)
        if self.identity.verify_device(token, "csf.read") != device:
            raise StreamError("unauthorized")
        return page

    def resolve(self, token, *, epoch, revision, reference):
        device = self.identity.verify_device(token, "memory.read")
        j = self._journal(device)
        if epoch != j.epoch:
            raise StreamError("epoch_mismatch")
        result = MemoryRevision(j).resolve(
            device.claim(), revision, reference,
            lambda claim, rev, ref: self.memory_lookup(device.account, device, rev, ref))
        if self.identity.verify_device(token, "memory.read") != device:
            raise StreamError("unauthorized")
        return result


def create_identity_app(identity, access):
    """Opt-in TLS-only API. No caller-supplied tenant, account or brain selection."""
    if access.identity is not identity:
        raise ValueError("authority_mismatch")
    app = web.Application(client_max_size=32768)

    def bearer(req):
        value = req.headers.get("Authorization", "")
        if not value.startswith("Bearer "):
            raise StreamError("unauthorized")
        return value[7:]

    async def payload(req, keys):
        value = await req.json()
        if not isinstance(value, dict) or set(value) != set(keys):
            raise ValueError("invalid payload")
        return value

    @web.middleware
    async def errors(req, handler):
        try:
            response = await handler(req)
        except StreamError as exc:
            # Generic responses avoid account/tenant existence disclosure.
            response = web.json_response({"error": "request unavailable"}, status=401)
        except (ValueError, TypeError):
            response = web.json_response({"error": "invalid request"}, status=400)
        response.headers["Cache-Control"] = "private, no-store"
        return response

    app.middlewares.append(errors)

    async def challenge(req):
        p = await payload(req, ("issuer", "link", "consent"))
        if type(p["link"]) is not bool or type(p["consent"]) is not bool:
            raise ValueError
        nonce = await asyncio.to_thread(identity.challenge, p["issuer"],
            session=bearer(req) if p["link"] else None, consent=p["consent"])
        return web.json_response({"nonce": nonce})

    async def complete(req):
        p = await payload(req, ("issuer", "nonce", "credential", "link"))
        if type(p["link"]) is not bool:
            raise ValueError
        account, session = await asyncio.to_thread(identity.complete, p["issuer"],
            p["nonce"], p["credential"], session=bearer(req) if p["link"] else None)
        return web.json_response({"account": asdict(account), "session": session})

    async def invite(req):
        p = await payload(req, ("scopes",))
        body, code = await asyncio.to_thread(access.invite, bearer(req), p["scopes"])
        return web.json_response({"body_id": body, "enrollment_code": code})

    async def redeem(req):
        p = await payload(req, ("enrollment_code",))
        device, token = await asyncio.to_thread(identity.redeem, p["enrollment_code"])
        return web.json_response({"body_id": device.body_id, "brain_id": device.account.brain_id,
                                  "token": token, "scopes": sorted(device.scopes), "epoch": device.epoch})

    async def devices(req):
        return web.json_response({"devices": await asyncio.to_thread(
            identity.list_devices, bearer(req))})

    async def revoke(req):
        p = await payload(req, ("body_id",))
        await asyncio.to_thread(identity.revoke, bearer(req), p["body_id"])
        return web.json_response({"revoked": True})

    async def logout(req):
        await asyncio.to_thread(identity.logout, bearer(req))
        return web.json_response({"logged_out": True})

    async def binding(req):
        return web.json_response(await asyncio.to_thread(access.binding, bearer(req)))

    async def read(req):
        p = await payload(req, ("epoch", "after_seq", "limit"))
        return web.json_response(await asyncio.to_thread(access.read, bearer(req), **p))

    async def resolve(req):
        p = await payload(req, ("epoch", "revision", "reference"))
        return web.json_response({"memory": await asyncio.to_thread(
            access.resolve, bearer(req), **p)})

    app.router.add_post("/v1/identity/challenge", challenge)
    app.router.add_post("/v1/identity/complete", complete)
    app.router.add_post("/v1/identity/logout", logout)
    app.router.add_post("/v1/devices/invite", invite)
    app.router.add_post("/v1/devices/redeem", redeem)
    app.router.add_get("/v1/devices", devices)
    app.router.add_post("/v1/devices/revoke", revoke)
    app.router.add_get("/v1/csf/binding", binding)
    app.router.add_post("/v1/csf/read", read)
    app.router.add_post("/v1/memory/resolve", resolve)
    return app
