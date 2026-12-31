"""Explicit, per-credential numeric scratchpads. Never send memory to a provider."""
from collections import OrderedDict
import threading,time,re
from exact import calculate

class Memory:
    def __init__(self):
        self.lock=threading.Lock()
        self.data=OrderedDict()

    def run(self,owner,session,command):
        if not isinstance(session,str) or not re.fullmatch('[a-zA-Z0-9_-]{1,48}',session):raise ValueError
        key=owner,session
        with self.lock:
            now=time.monotonic()
            while self.data and (now-next(iter(self.data.values()))[0]>1800):
                self.data.popitem(last=False)
            if command=='forget':
                self.data.pop(key,None)
                return 'Cleared',dict(tool='session memory')
            values=self.data.get(key,(0,{}))[1].copy()
            match=re.fullmatch(r'let ([a-z][a-z0-9_]{0,20}) = (.+)',command)
            if match:
                name,expr=match.groups()
            elif command.startswith('calc '):
                name,expr=None,command[5:]
            else:raise ValueError
            if len(expr)>512 or re.search(r'(?<=[\d.)])\$|\$[a-z][a-z0-9_]*\.',expr):raise ValueError
            expanded=re.sub(r'\$([a-z][a-z0-9_]*)',lambda m:'('+values[m[1]]+')',expr)
            result,meta=calculate(expanded)
            if name:
                if len(result)>240 or (len(values)>=32 and name not in values):raise ValueError
                values[name]=result
            self.data[key]=(now,values)
            self.data.move_to_end(key)
            if len(self.data)>128:self.data.popitem(last=False)
            return result,dict(meta,saved=name,variables=sorted(values))
