import json,os,tempfile,unittest,urllib.request,urllib.error,itertools
from pathlib import Path
import server as z
from test_gateway import start
from logic import logic
from planner import plan,verify

class Ultra(unittest.TestCase):
    def test_logic(self):
        # Eight possible worlds. Select any subset with a disjunction.
        worlds=list(itertools.product([False,True],repeat=3))
        for mask in range(256):
            allowed=[w for i,w in enumerate(worlds) if mask>>i&1]
            formula=' or '.join('('+' and '.join(('' if v else 'not ')+name for v,name in zip(w,'abc'))+')' for w in allowed)
            result,m=logic('logic\n'+(formula or 'a and not a')+'\n? a and b or not c')
            truth={a and b or not c for a,b,c in allowed}
            self.assertEqual(result,'inconsistent' if not truth else 'undetermined' if len(truth)==2 else 'entailed' if True in truth else 'refuted')
            self.assertEqual(m['matches'],len(allowed))
            for key,d in m['witnesses'].items():
                self.assertIn((d['a'],d['b'],d['c']),allowed)
                self.assertEqual(d['a'] and d['b'] or not d['c'],key=='true')

    def test_invalid(self):
        for p in ['logic\n? a()', 'logic\n? a or bad','logic\n? a + b','logic\n? a or b or c or d or e or f or g or h or i or j or k or l or m']:
            with self.assertRaises((SyntaxError,ValueError)):logic(p)
        for p in ['make24 1 2 3','make24 0 2 4 6','make24 1 2 3 100','make24 1 2 3 4 5']:
            with self.assertRaises(ValueError):plan(p)
        with self.assertRaises(ValueError): verify([1,2,3,4],'24')

    def test_ultra(self):
        for behavior,count in [('pass',9),('fix',12),('fail',12)]:
            def mock(model,messages):
                q=messages[-1]['content']
                if q.startswith('Translate'):
                    return json.dumps(dict(task='calc 7*6' if model=='c' else 'calc 5*8')),5
                if 'Return exactly PASS' in q:
                    return ('PASS' if behavior=='pass' or behavior=='fix' and '"candidate": "42"' in q else 'Recompute'),5
                if q.startswith('Re-evaluate'):return '42',5
                return ('42' if behavior=='pass' else '40'),5
            text,m=z.pipeline([dict(role='user',content='7*6')],'ultra',mock,dict(base='a',alternate='b',critic='c'),lambda t:z.exact(t,z.solve))
            self.assertEqual(m['calls'],count)
            self.assertEqual(m['tokens'],count*5)
            self.assertEqual(m['translation'],'different inputs')
            self.assertFalse(m['verified'])
            if behavior=='fail':
                self.assertEqual(m['status'],'abstained')
                self.assertNotIn('40',text)
            else:self.assertEqual(text,'42')

    def test_http(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=start()
            z.DB=os.path.join(tmp,'test.sqlite')
            def send(text,cap):
                data=dict(model='zenith-ultra',messages=[dict(role='user',content=text)],max_calls=cap)
                req=urllib.request.Request(base+'/v1/chat/completions',json.dumps(data).encode(),{'Authorization':'Bearer '+z.ADMIN})
                return json.load(urllib.request.urlopen(req))
            self.assertIn('zenith-ultra',[m['id'] for m in json.load(urllib.request.urlopen(base+'/v1/models'))['data']])
            with self.assertRaises(urllib.error.HTTPError) as e:send('question',11)
            self.assertEqual(e.exception.code,400)
            for text in ['make24 3 3 8 8','logic\na\n? a','calc 4/3']:
                self.assertEqual(send(text,0)['zenith']['calls'],0)
            meta=send('question',12)['zenith']
            self.assertEqual((meta['status'],meta['calls']),('abstained',12))
if __name__=='__main__':unittest.main()
