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
            for level,n in zip(["direct","review","deep","max"],[1,3,4,7]):
                meta=post("/v1/chat/completions",key,model="zenith",messages=[dict(role="user",content="test")],reasoning_effort=level)["zenith"]
                self.assertEqual((meta["calls"],meta["tokens"]),(n,n*12))
            with self.assertRaises(urllib.error.HTTPError) as ex: post("/issue",key)
            self.assertEqual(ex.exception.code,401)
            post("/revoke",z.ADMIN,value=key[:12])
            with self.assertRaises(urllib.error.HTTPError) as ex: post("/v1/chat/completions",key)
            self.assertEqual(ex.exception.code,401)
    def test_solver(self):
        self.assertEqual(z.solve("solve x,y in 0..9\nx+y=7\nx*y=12")[1]["matches"],2)
        for s in ["solve x in 0..2\nprint(x)=0","solve x,y in 0..999\nx=1"]:
            with self.assertRaises(ValueError): z.solve(s)
if __name__=="__main__": unittest.main()
