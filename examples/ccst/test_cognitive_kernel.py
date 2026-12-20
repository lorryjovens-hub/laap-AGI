import unittest
from dataclasses import replace
from cognitive_kernel import Affect, Event, State, transition, policy, checkpoint, restore, demo

class KernelTests(unittest.TestCase):
    def test_intervention(self):
        r = demo()
        self.assertEqual(r['active_action'], 'verify')
        self.assertEqual(r['intervention_action'], 'explore')
        self.assertEqual(r['ablation_action'], 'explore')
    def test_memory(self):
        r = demo()
        self.assertGreater(r['active_memory'][-1][1], r['ablation_memory'][-1][1])
    def test_checkpoint(self):
        s = transition(State('id'), Event('1', -1, .5, .9))
        self.assertEqual(restore(checkpoint(s)), s)
        self.assertEqual(transition(restore(checkpoint(s)), Event('2', 0, 0, 0)), transition(s, Event('2', 0, 0, 0)))
    def test_duplicate(self):
        e = Event('1', -1, .5, .9)
        s = transition(State('id'), e)
        self.assertEqual(transition(s, e), s)
    def test_permissions(self):
        s = replace(State('id'), affect=Affect(-1, 1, 1))
        self.assertEqual(policy(s, {'explore'}), 'explore')
        self.assertIsNone(policy(s, set()))
    def test_decay(self):
        s = State('id', affect=Affect(-1, 1, 1))
        n = transition(s, Event('neutral', 0, 0, 0))
        self.assertLess(n.affect.arousal, s.affect.arousal)
        self.assertGreater(n.affect.valence, s.affect.valence)
    def test_invalid(self):
        with self.assertRaises(ValueError): Affect(float('nan'), 0, 0)
        with self.assertRaises(ValueError): Event('1', 0, 0, 2)

if __name__ == '__main__': unittest.main()
