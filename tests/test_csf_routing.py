import unittest
from laap_brain.csf_routing import Backend, Request, route


class Routing(unittest.TestCase):
    def test_deterministic_capability_privacy_budget(self):
        text = frozenset({"text"})
        vision = frozenset({"text", "vision"})
        backends = [
            Backend("cloud", 2, vision, False, True, 50, 0.01),
            Backend("local-small", 1, text, True, True, 30, 0),
            Backend("local-vision", 2, vision, True, True, 80, 0, "openvino"),
            Backend("offline", 2, vision, True, False, 1, 0),
        ]
        self.assertEqual([b.name for b in route(Request(text, 1, 100, .1), backends)],
                         ["local-small", "local-vision", "cloud"])
        self.assertEqual([b.name for b in route(Request(vision, 2, 100, .1, True), backends)],
                         ["local-vision"])
        self.assertEqual(route(Request(vision, 2, 40, .1, True), backends), ())
        self.assertEqual(route(Request(vision, 2, 100, .1, True, "sycl"), backends), ())
        with self.assertRaises(ValueError):
            route(Request(text, 1, float("nan"), 1), backends)
        with self.assertRaises(ValueError):
            route(Request(text, 1, 100, 1), backends + backends)
