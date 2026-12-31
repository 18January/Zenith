import unittest
from agent import answer,Budget
def fake(turns,n):
    return '45 / 3',23,'stop'
def ask(text):
    return [{'role':'user','content':text}]
class LocalAgent(unittest.TestCase):
    def test_guard(self):
        with self.assertRaises(Budget):answer(ask('Describe the Moon'),fake,cap=0)
        self.assertEqual(answer(ask('Calculate 5+7'),fake,cap=0)[0],'12')
        self.assertEqual(answer(ask('What is 18% of 250?'),fake,cap=0)[0],'45')
    def test_conversation(self):
        chat=ask('Calculate 6/4')+[dict(role='assistant',content='3/2')]+ask('Now increase that by 20%')
        self.assertEqual(answer(chat,fake,cap=0)[0],'9/5')
        chat[1]['content']='Unexpected data'
        with self.assertRaises(Budget):answer(chat,fake,cap=0)
    def test_translation(self):
        v,m=answer(ask('How many groups of 3 make 45?'),fake)
        self.assertEqual((v,m['calls']),('15',1))
        self.assertIn('unverified',m['status'])
        def cut(t,n):return '4+5',8,'length'
        self.assertEqual(answer(ask('How many items remain from 9?'),cut)[1]['status'],'truncated')
    def test_no_partial_match(self):
        with self.assertRaises(Budget):answer(ask('What is 45% of 30 if I double it?'),fake,cap=0)
    def test_variants(self):
        for q,v in [('Compute (3+2)*8','40'),('What is 32 divided by 4?','8'),('Find the coefficient of x^2 in (2x+4)(3x-5)','6'),('How many groups of two distinct integers from 1 to 8 inclusive sum to 9?','4')]:
            self.assertEqual(answer(ask(q),fake,cap=0)[0],v)
