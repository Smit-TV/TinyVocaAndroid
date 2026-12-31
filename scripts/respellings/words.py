import zipfile,gzip,re,sys,os,functools
from pathlib import Path
import msgpack
S=Path(__file__).resolve().parents[2]/"build/respellings/src"
@functools.lru_cache(None)
def freq(lang):
    """word -> zipf"""
    z=zipfile.ZipFile(S/"wordfreq.whl"); names=set(z.namelist())
    n=next((f"wordfreq/data/{k}_{lang}.msgpack.gz" for k in ("large","small") if f"wordfreq/data/{k}_{lang}.msgpack.gz" in names),None)
    if not n: return {}
    data=msgpack.unpackb(gzip.decompress(z.read(n)),raw=False)
    return {w:9-i/100 for i,b in enumerate(data[1:]) for w in b}
def wiki(name):
    """word -> [ [phones], ... ]"""
    out={}
    for l in open(S/"wp"/f"{name}.tsv",encoding="utf-8"):
        w,p=l.rstrip("\n").split("\t"); out.setdefault(w,[]).append(p.split())
    return out
