"""Pass a trusted humanize Git checkout containing the base and local fix."""
import subprocess, sys, tempfile, pathlib, json
from check import models
def check(ref):
    with tempfile.TemporaryDirectory() as root:
        subprocess.run(['git','-C',sys.argv[1],'archive','--format=tar','-o',root+'/code.tar',ref,'src/humanize'],check=True)
        import tarfile
        with tarfile.open(root+'/code.tar') as archive:
            archive.extractall(path=root,filter='data')
        pathlib.Path(root,"src/humanize/_version.py").write_text("__version__ = 'local'")
        code="""import sys,json
sys.path.insert(0,'src')
import humanize
print(json.dumps([humanize.naturalsize(10**15+i,format='%d') for i in range(-11,12)]))"""
        output=subprocess.check_output([sys.executable,'-I','-B','-c',code],cwd=root,text=True)
        return json.loads(output)
if __name__=='__main__':
    old,new=check('50a9085'),check('e7f1bf4')
    expected=['999 TB' if i<0 else '1 PB' for i in range(-11,12)]
    assert new==expected and old!=expected
    print('Offset errors before local fix:',[i-11 for i,v in enumerate(old) if v!=expected[i]])
    for m in models:
        # End at the unit boundary. Use offsets, rather than passing huge timestamps.
        probes=m.plan(-10,0,[-6,-5,-3,-2,-1,0,1,-10,-11],budget=5)['probes']
        print(m.VERSION,probes,'before',sum(old[i+11]!=expected[i+11] for i in probes),
              'after',sum(new[i+11]!=expected[i+11] for i in probes))
