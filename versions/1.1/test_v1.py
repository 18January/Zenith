import unittest
from pipeline import pipeline
from memory import Memory

class Review(unittest.TestCase):
    def test_depth(self):
        for n in (3,6,9):
            def invoke(role,turns):
                q=turns[-1]['content']
                if q.startswith('Give the requested'):return ('one' if n==3 else role),1
                if q.startswith('Check both'):return 'PASS',1
                if q.startswith('Check the final'):return ('PASS' if n==6 else 'wrong'),1
                return 'revision',1
            _,m=pipeline([],'adaptive',invoke,dict(base='a',critic='b',alternate='c'))
            self.assertEqual(m['calls'],n)
            self.assertEqual(m['status']=='abstained',n==9)
    def test_scope(self):
        mem=Memory()
        mem.run('a','one','let rate = 1/3')
        self.assertEqual(mem.run('a','one','calc $rate*9')[0],'3')
        for pair in [('b','one'),('a','two')]:
            with self.assertRaises(KeyError):mem.run(*pair,'calc $rate')
        mem.run('a','one','forget')
        with self.assertRaises(KeyError):mem.run('a','one','calc $rate')

from exact import exact,eligible
from server import solve
class Tools(unittest.TestCase):
    def test_commands(self):
        for command,expected in [
          ('prove (x-3)**2 = x*x-6*x+9','proved'),
          ('prove x*x = x','disproved'),
          ('compare x in -5..9\nx//2\n(x-x%2)//2','equivalent in range'),
          ('compare x in -3..5\nx//x\n1','different'),
          ('compare x in 0..2\n1//x\n2//x','undefined'),
          ('bayes a\na 1/4 1/2\nb 3/4 1/6','1/2'),
          ('schedule\na 4\nb 1\nc 2 a b','6')]:
            self.assertTrue(eligible([dict(role='user',content=command)]))
            self.assertEqual(exact(command,solve)[0],expected)
    def test_invalid(self):
        for cmd in ['prove x**99 = 0','prove xx = 1','compare x in 1..20000\nx\nx','compare x in 0..1\nprint(x)\nx','schedule\na 1 b\nb 1 a','schedule\na 2 b','bayes a\na 1/2 0\nb 1/2 0']:
            with self.assertRaises(ValueError):exact(cmd,solve)

class Integration(unittest.TestCase):
    def test_flow(self):
        import json
        for k in range(1,51):
            q='flow '+json.dumps([dict(name='duration',task=f'schedule\na {k}\nb 9\nc 3 a b'),dict(name='price',task='calc $duration*3/2'),dict(name='net',task='calc $price*2')])
            self.assertEqual(exact(q,solve)[0],str((max(k,9)+3)*3))
        for data in [[],[dict(name='x',task='calc $x')],[dict(name='x',task='calc 1')]*2,[dict(name='x',task='flow []')]]:
            with self.assertRaises(ValueError):exact('flow '+json.dumps(data),solve)
    def test_gateway_v1(self):
        import tempfile,os,urllib.request,urllib.error,json
        import server as z
        from test_gateway import start
        with tempfile.TemporaryDirectory() as td:
            base=start()
            z.DB=os.path.join(td,'demo.db')
            def post(model,q,**kw):
                body=dict(model=model,messages=[dict(role='user',content=q)],**kw)
                r=urllib.request.Request(base+'/v1/chat/completions',json.dumps(body).encode(),{'Authorization':'Bearer '+z.ADMIN})
                return json.load(urllib.request.urlopen(r))
            post('zenith-local','let x = 15',session='trial')
            self.assertEqual(post('zenith-local','calc $x*3',session='trial')['choices'][0]['message']['content'],'45')
            for model,params in [('zenith-adaptive',dict(session='trial')),('zenith-adaptive',dict(max_calls=8)),('zenith-local',dict(session='other'))]:
                with self.assertRaises(urllib.error.HTTPError) as err:post(model,'calc $x*3',**params)
                self.assertEqual(err.exception.code,400)
            self.assertEqual(post('zenith-adaptive','prove x+1=1+x',max_calls=0)['zenith']['calls'],0)
            self.assertEqual(post('zenith-adaptive','question')['zenith']['status'],'abstained')
    def test_language_inputs(self):
        from language_eval import prompts
        items=list(prompts(5,123))
        self.assertEqual(len(items),40)
        for _,q,_ in items:self.assertFalse(eligible([dict(role='user',content=q)]))
