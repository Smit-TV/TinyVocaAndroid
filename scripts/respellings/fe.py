"""Words -> phones by a front end of the app."""
import sys, json, os, time
from pathlib import Path
import onnxruntime  # noqa
_I=onnxruntime.InferenceSession
def _one(*a,**k):
    o=k.pop("sess_options",None) or (a[1] if len(a)>1 and a[1] is not None else None) or onnxruntime.SessionOptions()
    o.intra_op_num_threads=1; o.inter_op_num_threads=1
    return _I(a[0],o,*a[2:],**k)
onnxruntime.InferenceSession=_one
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"app/src/main/python")); sys.path.insert(0,str(ROOT/"scripts"))
from tvf import api, js
import js_in_node
js.run=js_in_node.run
V=Path(os.environ["TVF_VOICES"])
api.set_dictionary(str(V/"en-phonemizer/phonemizer"))
CAT=json.loads((ROOT/"app/src/main/assets/catalog.json").read_text())["packages"]
def fronts():
    """kind -> (language, [packages that are on the disk])"""
    out={}
    for i,p in CAT.items():
        k=p.get("frontend")
        if k: out.setdefault(k,(p["language"],[]))[1].append(i)
    return out
class Front:
    def __init__(s,kind,pkg):
        s.kind=kind; s.cfg=V/pkg/"model.json"; s.fe=api._frontend(kind,str(s.cfg)); s.sym=None
        fe=s.fe
        if hasattr(fe,"_phonemize"):
            g=getattr(fe._phonemize,"__globals__",{}); s.sym=g.get("SYMBOLS")
        if not s.sym:
            d=json.loads(s.cfg.read_text()) if s.cfg.exists() else {}
            s.sym=api._symbols(d)
    def __call__(s,w):
        """[(symbol, stress)] without the marks at both ends; None if nothing"""
        try: ids,st=s.fe.encode(w)
        except Exception: return None
        r=[(s.sym[i],t) for i,t in zip(ids,st)]
        return r
if __name__=="__main__":
    for k,(l,ps) in fronts().items():
        here=[p for p in ps if (V/p).exists()]
        if not here: print(k,l,"NO",ps); continue
        try:
            f=Front(k,here[0]); f("a"); t=time.time(); n=0
            for w in ["WhatsApp","Google","Bluetooth","browser","London"]*4: r=f(w); n+=1
            dt=(time.time()-t)/20
            print(k,l,len(f.sym or []),f"{dt*1000:.2f}ms",*[" ".join(x+str(y) for x,y in f(w) or []) for w in ("WhatsApp","browser")],sep=" | ",flush=True)
        except Exception as e: print(k,l,here[0],"ERR",repr(e)[:200],flush=True)
