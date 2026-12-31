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

    def test_boundaries(self):
        result=plan(0,100,[40,99,0,1,100,-1,101],4)
        self.assertEqual(result['probes'],[0,100,-1,99])

    def test_gaps(self):
        out=plan(0,10,[0,10,9,-1],50)['probes']
        self.assertEqual(out[4],4)
        self.assertEqual(sorted(out),list(range(-1,12)))
        self.assertEqual(len(plan(0,10**10,[1],4096)['probes']),64)
