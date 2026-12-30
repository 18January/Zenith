"""Explicit one-time download. All chat inference stays local."""
import hashlib,os,shutil,tempfile,urllib.request,sys
from pathlib import Path
from local_model import DEFAULT
SHA='74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db'
URL='https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/main/'+DEFAULT.name
def sha(path):
    h=hashlib.sha256()
    with open(path,'rb') as f:
        for chunk in iter(lambda:f.read(1048576),b''):h.update(chunk)
    return h.hexdigest()
def install():
    DEFAULT.parent.mkdir(exist_ok=True)
    if DEFAULT.exists():
        if sha(DEFAULT)!=SHA:raise SystemExit('Unexpected weights found. Move them aside before installing.')
        return
    with tempfile.NamedTemporaryFile(dir=DEFAULT.parent,delete=False) as out:
        temp=Path(out.name)
    try:
        print('Installing Qwen2.5-0.5B-Instruct Q4_K_M (491 MB)',flush=True)
        with (open(sys.argv[1],'rb') if len(sys.argv)>1 else urllib.request.urlopen(URL,timeout=300)) as src, temp.open('wb') as dest:
            shutil.copyfileobj(src,dest,1048576)
        if sha(temp)!=SHA:raise SystemExit('Checksum mismatch. No model installed.')
        os.replace(temp,DEFAULT)
    finally:temp.unlink(missing_ok=True)
if __name__=='__main__':
    install()
    print('Verified',DEFAULT.name)
