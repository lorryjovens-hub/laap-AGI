import os
import unittest
from unittest.mock import patch

from aiohttp import web
from aiohttp.test_utils import AioHTTPTestCase
from laap_brain.continuity import install_recall, PATH, SCHEMA, validate_query


class RecallContract(AioHTTPTestCase):
    async def get_application(self):
        app = web.Application()
        async def recall(request):
            body = await request.json()
            if body["query"] == "error":
                return web.json_response({"error": "test"}, status=500)
            rows = [] if body["query"] == "empty" else [{"id": "1", "text": "shared"}]
            return web.json_response({"memories": rows})
        install_recall(app, recall)
        return app

    async def test_contract(self):
        env = {"LAAP_CONTINUITY_BRAIN_ID": "test-brain", "LAAP_CONTINUITY_TOKEN": "x" * 40}
        body = {"brain_id": "test-brain", "query": "hello", "limit": 3}
        headers = {"Authorization": "Bearer " + env["LAAP_CONTINUITY_TOKEN"]}
        with patch.dict(os.environ, env):
            r = await self.client.post(PATH, json=body)
            self.assertEqual(r.status, 401)
            r = await self.client.post(PATH, json={**body, "brain_id": "other"}, headers=headers)
            self.assertEqual(r.status, 403)
            r = await self.client.post(PATH, json={**body, "limit": True}, headers=headers)
            self.assertEqual(r.status, 400)
            r = await self.client.post(PATH, json=body, headers=headers)
            self.assertEqual(r.status, 200)
            d = await r.json()
            self.assertEqual(d["schema"], SCHEMA)
            self.assertEqual(d["memories"], [{"id": "1", "text": "shared"}])
            r = await self.client.post(PATH, json={**body, "query": "empty"}, headers=headers)
            self.assertEqual((await r.json())["status"], "unconfirmed_empty")
            r = await self.client.post(PATH, json={**body, "query": "error"}, headers=headers)
            self.assertEqual(r.status, 503)


class Validation(unittest.TestCase):
    def test_bounds(self):
        for q, n in [("", 3), ("a" * 501, 3), ("ok", True), ("ok", 21)]:
            with self.assertRaises(ValueError):
                validate_query(q, n)


if __name__ == "__main__":
    unittest.main()
