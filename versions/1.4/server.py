import screening
"""January World / Zenith. Single-user loopback prototype."""
import agent, local_model
import ast, concurrent.futures, hashlib, itertools, json, os, re, secrets, sqlite3, threading, time, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib import request, parse, error

from pipeline import pipeline, LIMITS, PROFILES
from exact import exact, eligible
from memory import Memory
memory=Memory()
ALT=os.getenv("ALT_MODEL","")
CRITIC=os.getenv("CRITIC_MODEL","")
def roles():
    return dict(base=MODEL,alternate=ALT or MODEL,critic=CRITIC or MODEL)

ROOT = Path(__file__).resolve().parent
PORT = int(os.getenv("ZENITH_PORT","8787"))
HOST = f"127.0.0.1:{PORT}"
ADMIN = secrets.token_urlsafe(32)
BASE = os.getenv("MODEL_BASE","").rstrip("/")
MODEL = os.getenv("MODEL_NAME","")
KEY = os.getenv("MODEL_KEY","")
DB = Path(os.getenv("ZENITH_DB",str(ROOT/"keys.sqlite")))
slots = threading.BoundedSemaphore(2)
os.umask(0o077)

def digest(key):
    return hashlib.sha256(key.encode()).hexdigest()

def keys(action, value=""):
    with sqlite3.connect(DB) as db:
        db.execute("CREATE TABLE IF NOT EXISTS keys(hash TEXT PRIMARY KEY,id TEXT UNIQUE,name TEXT,uses INTEGER DEFAULT 0)")
        if action=="issue":
            key="zen_"+secrets.token_urlsafe(32)
            db.execute("INSERT INTO keys(hash,id,name) VALUES(?,?,?)",(digest(key),key[:12],str(value)[:48]))
            return {"key":key}
        if action=="auth":
            return db.execute("UPDATE keys SET uses=uses+1 WHERE hash=?",(digest(value),)).rowcount
        if action=="revoke":
            db.execute("DELETE FROM keys WHERE id=?",(value,))
        return {"keys":db.execute("SELECT id,name,uses FROM keys ORDER BY rowid DESC").fetchall(),"model":MODEL or ("Local weights available" if local_model.PATH.is_file() else "Solvers only"),"roles":roles(),"version":"1.4"}

# Bounded integer constraint solver. No Python execution.
def expression(s, names):
    tree=ast.parse(s.strip(),mode="eval")
    if sum(1 for _ in ast.walk(tree))>40: raise ValueError
    def compile_node(n):
        if isinstance(n,ast.Name) and n.id in names:
            i=names.index(n.id)
            return lambda v:v[i]
        if isinstance(n,ast.Constant) and type(n.value)==int and abs(n.value)<=1000000:
            return lambda v:n.value
        if isinstance(n,ast.UnaryOp) and isinstance(n.op,ast.USub):
            a=compile_node(n.operand)
            return lambda v:-a(v)
        if isinstance(n,ast.BinOp) and type(n.op) in (ast.Add,ast.Sub,ast.Mult):
            a,b=compile_node(n.left),compile_node(n.right)
            op={ast.Add:int.__add__,ast.Sub:int.__sub__,ast.Mult:int.__mul__}[type(n.op)]
            return lambda v:op(a(v),b(v))
        raise ValueError
    return compile_node(tree.body)

def solve(prompt):
    header,*rules=prompt.strip().splitlines()
    m=re.fullmatch(r"solve ([a-z](?:,[a-z]){0,4}) in (-?\d{1,5})\.\.(-?\d{1,5})",header.strip())
    if not m or not 1<=len(rules)<=10: raise ValueError
    names=m[1].split(",")
    lo,hi=int(m[2]),int(m[3])
    if len(set(names))!=len(names) or hi<lo or (hi-lo+1)**len(names)>250000: raise ValueError
    tests=[]
    for rule in rules:
        left,op,right=re.split(r"(<=|>=|!=|==|=|<|>)",rule)
        check={"=":int.__eq__,"==":int.__eq__,"!=":int.__ne__,"<":int.__lt__,">":int.__gt__,"<=":int.__le__,">=":int.__ge__}[op]
        tests.append((expression(left,names),check,expression(right,names)))
    count=0
    examples=[]
    for v in itertools.product(range(lo,hi+1),repeat=len(names)):
        if all(test(a(v),b(v)) for a,test,b in tests):
            count+=1
            if count<=5: examples.append(", ".join(f"{k}={x}" for k,x in zip(names,v)))
    return "\n".join(examples or ["No solution in this range."]),dict(matches=count,assignments=(hi-lo+1)**len(names),constraints=len(tests))

class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self,*args): return None

def invoke(model,messages):
    headers={"Content-Type":"application/json"}
    if KEY: headers["Authorization"]="Bearer "+KEY
    data=json.dumps(dict(model=model,messages=messages,max_tokens=2048,stream=False)).encode()
    req=request.Request(BASE+"/chat/completions",data,headers)
    with request.build_opener(NoRedirect).open(req,timeout=120) as resp:
        obj=json.loads(resp.read(4000000))
    choice=obj["choices"][0]
    answer=choice["message"]["content"]
    if choice.get("finish_reason") in ("length","content_filter") or not isinstance(answer,str) or not answer.strip() or len(answer)>32000:
        raise RuntimeError
    return answer,(obj.get("usage") or {}).get("total_tokens")

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def send(self,obj,status=200):
        html=isinstance(obj,bytes)
        data=obj if html else json.dumps(obj).encode()
        self.send_response(status)
        self.send_header("Content-Type",("text/html" if html else "application/json")+"; charset=utf-8")
        self.send_header("Cache-Control","no-store")
        self.send_header("Content-Security-Policy","default-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'")
        self.send_header("Content-Length",str(len(data)))
        self.end_headers()
        self.wfile.write(data)
    def fail(self,msg,status=400): self.send({"error":{"message":msg}},status)
    def do_GET(self):
        if self.path=="/v1/models" and self.headers.get("Host")==HOST:
            ids=["zenith-local","zenith","zenith-agent","zenith-base",*PROFILES]
            return self.send(dict(object="list",data=[dict(id=i,object="model",owned_by="January World") for i in ids]))
        if self.headers.get("Host")!=HOST or self.path!="/": return self.fail("Unknown route",404)
        self.send((ROOT/"index.html").read_bytes())
    def do_POST(self):
        if self.headers.get("Host")!=HOST or self.headers.get("Origin","http://"+HOST)!="http://"+HOST: return self.fail("Forbidden",403)
        auth=self.headers.get("Authorization","")
        admin=secrets.compare_digest(auth.encode(),("Bearer "+ADMIN).encode())
        if not admin and (self.path not in ("/v1/chat/completions","/v1/screen") or not auth.startswith("Bearer ") or not keys("auth",auth[7:])): return self.fail("Invalid key",401)
        try:
            size=int(self.headers.get("Content-Length","0"))
            if not 0<size<=100000: return self.fail("Request size out of range",413)
            d=json.loads(self.rfile.read(size))
            if not isinstance(d,dict): raise ValueError
            if admin and self.path in ("/issue","/revoke","/list"):
                return self.send(keys(self.path[1:],str(d.get("value",""))))
            if self.path=="/v1/screen":
                try: result=screening.plan(**d)
                except (TypeError, ValueError): return self.fail("Invalid screening request",400)
                return self.send(result)
            if self.path!="/v1/chat/completions": return self.fail("Unknown route",404)
            msgs=d["messages"]
            if not isinstance(msgs,list) or not msgs or any(m["role"] not in ("system","user","assistant") or not isinstance(m["content"],str) or set(m)!={"role","content"} for m in msgs): raise ValueError
            model=d["model"]
            if model not in ("zenith","zenith-local","zenith-agent","zenith-base",*PROFILES): raise ValueError
            level=d.get("reasoning_effort",PROFILES.get(model,"deep"))
            if level not in LIMITS or d.get("stream") or PROFILES.get(model,level)!=level: raise ValueError
            cap=d.get("max_calls",LIMITS[level])
            if type(cap)!=int or cap<0: raise ValueError
        except Exception: return self.fail("Expected non-streaming text messages, valid model and effort.")
        if not slots.acquire(False): return self.fail("Both workers busy",429)
        try:
            start=time.monotonic()
            if model in ('zenith-agent','zenith-base'):
                limit=d.get('max_tokens',256)
                if 'session' in d or 'reasoning_effort' in d or type(limit)!=int or not 1<=limit<=768:
                    return self.fail('Use messages and 1–768 max_tokens for on-device models.')
                def generate(data,n):
                    if not local_model.PATH.is_file():
                        raise FileNotFoundError
                    return local_model.complete(data,n)
                try:
                    level=model[7:]
                    if model=='zenith-agent':
                        answer,meta=agent.answer(msgs,generate,limit,cap)
                    else:
                        if cap<1:raise agent.Budget
                        answer,tokens,finish=generate(msgs,limit)
                        meta=dict(calls=1,tokens=tokens,finish=finish,status='unverified',route='base',stages=[])
                except (ImportError,FileNotFoundError):
                    return self.fail('Run sh start_local.sh to install local Qwen and its runtime.',503)
                except agent.Budget:
                    return self.fail('Model call needed. Increase max_calls to 1.')
                except (SyntaxError,ValueError,ArithmeticError,RecursionError):
                    return self.fail('Check the math syntax, conversation length and final user message.')
            elif 'session' in d:
                if model!='zenith-local' or len(msgs)!=1 or msgs[0]['role']!='user':
                    return self.fail('Sessions require zenith-local and one user message.')
                try:
                    answer,meta=memory.run(digest(auth),d['session'],msgs[0]['content'].strip())
                except (ValueError,KeyError,ArithmeticError,SyntaxError,RecursionError):
                    return self.fail('Invalid session calculation or missing variable.')
                meta.update(calls=0,tokens=0,status='exact',stages=[])
                level='session'
            elif model=="zenith-local" or (level in ("auto","deep","max","ultra","adaptive") and eligible(msgs)):
                try:
                    if not eligible(msgs): raise ValueError
                    answer,meta=exact(msgs[0]["content"],solve)
                    meta.update(calls=0,tokens=0,status="exact",stages=[])
                    if model=="zenith-local": level="exact"
                except Exception: return self.fail("Invalid exact task. Check syntax, bounds, and division by zero.")
            else:
                if cap<LIMITS[level]: return self.fail("max_calls is lower than the profile upper bound. No calls made.")
                if not BASE or not MODEL: return self.fail("No upstream model configured. See README.",503)
                answer,meta=pipeline(msgs,level,invoke,roles(),lambda task: exact(task,solve))
            meta["version"]="1.4"
            meta.update(seconds=round(time.monotonic()-start,3),effort=level)
            self.send(dict(id="chatcmpl-"+secrets.token_hex(10),created=int(time.time()),object="chat.completion",model=model,zenith=meta,choices=[dict(index=0,finish_reason=meta.get("finish","stop"),message=dict(role="assistant",content=answer))]))
        except error.HTTPError as e: self.fail(f"Model provider returned HTTP {e.code}",502)
        except Exception: self.fail("Model unavailable or invalid response. Check endpoint and model settings.",502)
        finally: slots.release()

if __name__=="__main__":
    url=parse.urlsplit(BASE)
    if BASE and not (url.scheme=="https" or (url.scheme=="http" and url.hostname in ("127.0.0.1","localhost","::1"))):
        raise SystemExit("Use HTTPS or a loopback model endpoint.")
    server=ThreadingHTTPServer(("127.0.0.1",PORT),Handler)
    link="http://"+HOST+"/#"+ADMIN
    print("Private admin link (keep secret):",link,flush=True)
    if not os.getenv("NO_BROWSER"): webbrowser.open(link)
    server.serve_forever()
