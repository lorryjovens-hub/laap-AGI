import unittest
from dataclasses import dataclass
from bridge import Wiring


@dataclass
class Source:
    modality: str
    features: frozenset


@dataclass
class Signal:
    source: str
    sequence: int
    captured_at: float
    features: dict
    confidence: float
    epoch: int


class ContractTests(unittest.TestCase):
    def setUp(self):
        self.w = Wiring(Signal, Source, {'a': ('aris', 'brain'), 'v': ('v4', 'brain'), 'c': ('csf', 'remote')})

    def test_aris_filters_private_and_untrusted_fields(self):
        s = self.w.project('a', 1, 10, {'arousal': .3, 'load': .2, 'narrative': 'private', 'command': 'ignored'}, epoch=1)
        self.assertEqual(s.features, {'aris_arousal': .3, 'aris_load': .2})

    def test_v4_nested_needs(self):
        s = self.w.project('v', 1, 10, {'needs': {'competence': .7}}, epoch=1)
        self.assertEqual(s.features, {'v4_competence': .7})
        self.assertEqual(self.w.bodies['v'], 'brain')

    def test_invalid_projections(self):
        for value in (float('nan'), float('inf'), True, -1, 2, '0.5'):
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.w.project('a', 1, 10, {'arousal': value}, epoch=1)
        with self.assertRaises(ValueError):
            self.w.project('a', 1, 10, {'command': 'ignored'}, epoch=1)
        with self.assertRaises(ValueError):
            self.w.project('a', 1, 10, {'arousal': .5}, epoch=0)

    def test_csf_requires_host_verifier(self):
        frame = {'consciousness': {'confidence': .8}, 'intent': {'command': 'ignored'}}
        with self.assertRaises(ValueError):
            self.w.verified_csf('c', 1, 10, frame, epoch=1, verify=lambda f, s: False)
        with self.assertRaises(ValueError):
            self.w.project('c', 1, 10, frame['consciousness'], epoch=1)
        s = self.w.verified_csf('c', 1, 10, frame, epoch=1, verify=lambda f, s: True)
        self.assertEqual(s.features, {'csf_confidence': .8})


if __name__ == '__main__':
    unittest.main()
