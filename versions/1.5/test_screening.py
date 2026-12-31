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
        self.assertEqual(len(plan(0,10**10,[1],64)['probes']),64)

    def test_evidence(self):
        from screening import evaluate
        d=dict(start=0,end=120,checks=[0,120],budget=125,renewal=True)
        self.assertEqual(evaluate(lambda _:True,**d)['verdict'],'passed')
        self.assertEqual(evaluate(lambda x:x!=37,**d)['failures'],[37])
        self.assertEqual(evaluate(lambda _:None,**d)['verdict'],'incomplete')
        d['budget']=5
        self.assertEqual(evaluate(lambda _:True,**d)['verdict'],'incomplete')

    def test_exhaustion_and_caps(self):
        for end in range(1,140):
            out=plan(0,end,[end,0],4096,True)
            self.assertTrue(out['exhaustive_plan'])
            self.assertEqual(len(set(out['probes'])),end+5)
        large=plan(0,10**11,[2],4096)
        self.assertEqual(len(large['probes']),4096)
        self.assertFalse(large['exhaustive_plan'])

    def test_margin(self):
        from screening import evaluate
        self.assertEqual(evaluate(lambda x:x!=22,start=0,end=20,checks=[1],budget=41,margin=10)['failures'],[22])
        with self.assertRaises(ValueError):
            plan(0,4,[1],margin=0)

    def test_fifth_boundary(self):
        self.assertEqual(plan(0,100,[40,99,0,1,100,-1,101])['probes'],[0,100,-1,99,101])

    def test_event(self):
        self.assertEqual(plan(0,100,[0,100,1],event=32)['probes'][:3],[0,100,32])
        with self.assertRaises(ValueError):
            plan(0,100,[1],event=110)
