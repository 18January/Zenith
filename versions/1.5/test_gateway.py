import os, tempfile, threading, json, unittest, urllib.request, urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import server as z

class Mock(BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def do_POST(self):
        assert self.path=="/v1/chat/completions"
        assert self.headers["Authorization"]=="Bearer fake-provider"
        d=json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        assert d["model"]=="mock"
        self.send_response(200)
        self.end_headers()
        self.wfile.write(json.dumps({"choices":[{"message":{"content":"test response"}}],"usage":{"total_tokens":12}}).encode())

def start():
    z.DB="test.sqlite"
    for cls in [Mock,z.Handler]:
        http=ThreadingHTTPServer(("127.0.0.1",0),cls)
        threading.Thread(target=http.serve_forever,daemon=True).start()
        z.HOST="127.0.0.1:"+str(http.server_port)
        if cls==Mock: z.BASE="http://"+z.HOST+"/v1"
    z.ALT=z.CRITIC=""
    z.MODEL="mock"
    z.KEY="fake-provider"
    return "http://"+z.HOST

class Test(unittest.TestCase):
    def test_gateway(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=start()
            z.DB=os.path.join(tmp,"test.sqlite")
            def post(path,key,**data):
                req=urllib.request.Request(base+path,json.dumps(data).encode(),{"Authorization":"Bearer "+key})
                return json.load(urllib.request.urlopen(req))
            key=post("/issue",z.ADMIN,value="example")["key"]
            self.assertEqual(post("/v1/screen",key,start=0,end=10,checks=[1,3],budget=1)["probes"],[1])
            with self.assertRaises(urllib.error.HTTPError) as err: post("/v1/screen","invalid")
            self.assertEqual(err.exception.code,401)
            for level,n in zip(["direct","review","deep","max"],[1,3,5,9]):
                meta=post("/v1/chat/completions",key,model="zenith",messages=[dict(role="user",content="test")],reasoning_effort=level)["zenith"]
                self.assertEqual((meta["calls"],meta["tokens"]),(n,n*12))
            for mode in ("local","auto","max","deep"):
                r=post("/v1/chat/completions",key,model="zenith-"+mode,messages=[dict(role="user",content="calc 0.1+0.2")],max_calls=0)
                self.assertEqual(r["choices"][0]["message"]["content"],"3/10")
                self.assertEqual(r["zenith"]["calls"],0)
            with self.assertRaises(urllib.error.HTTPError) as ex:
                post("/v1/chat/completions",key,model="zenith-max",messages=[dict(role="user",content="solve this problem")],max_calls=8)
            self.assertEqual(ex.exception.code,400)
            with self.assertRaises(urllib.error.HTTPError) as ex: post("/issue",key)
            self.assertEqual(ex.exception.code,401)
            post("/revoke",z.ADMIN,value=key[:12])
            with self.assertRaises(urllib.error.HTTPError) as ex: post("/v1/chat/completions",key)
            self.assertEqual(ex.exception.code,401)
    def test_adaptive(self):
        roles=dict(base="a",alternate="b",critic="c")
        for level,reply,n in [("max","PASS",8),("auto","same",2),("auto",None,5)]:
            answer,meta=z.pipeline([],level,lambda model,msgs:(reply or model,10),roles)
            self.assertEqual(meta["calls"],n)
            self.assertEqual(meta["tokens"],n*10)
            self.assertIn("b",[x["model"] for x in meta["stages"]])
        self.assertFalse(z.eligible([dict(role="user",content="solve this equation")]))
    def test_formalization(self):
        def fake(model,data):
            task=data[-1]["content"]
            if task.startswith("If this is an exact"): return '{"task":"calc 123*456"}',10
            if task.startswith("Resolve disagreements"): self.assertIn("56088",task)
            return "response",10
        _,m=z.pipeline([],"max",fake,z.roles(),lambda t:z.exact(t,z.solve))
        self.assertEqual(m["calculation"]["result"],"56088")
    def test_solver(self):
        self.assertEqual(z.solve("solve x,y in 0..9\nx+y=7\nx*y=12")[1]["matches"],2)
        for s in ["solve x in 0..2\nprint(x)=0","solve x,y in 0..999\nx=1"]:
            with self.assertRaises(ValueError): z.solve(s)
if __name__=="__main__": unittest.main()
