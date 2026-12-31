import unittest
from screening import plan


class Screening(unittest.TestCase):
    def test_states(self):
        self.assertEqual(plan(0,10,[5,2,3,8],3,True)['probes'][1:3],['active','cancelled'])

    def test_invalid(self):
        for bad in [[True],[1,1],[12],[],['active']]:
            with self.assertRaises(ValueError):
                plan(0,10,bad)
        with self.assertRaises(ValueError):
            plan(0,10,[1],0)

    def test_stable(self):
        for k in range(1,9):
            args = (0,10,[0,2,4,9,10])
            self.assertEqual(plan(*args,k)['probes'],plan(*args,10)['probes'][:k])
