import sys,time
from fe import *; import ph,words
en=api._frontend("en",None)._phonemizer
from dizione.symbols import SYMBOLS as ES
def eng(w):
    k=en.known(w)
    if not k: return None
    return k
if __name__=="__main__":
    print(ES); print([ (w,eng(w)) for w in ("whatsapp","browser","google","london")])
    f=words.freq("en"); print(len(f), list(f)[:5], [ (w,f.get(w)) for w in ("browser","whatsapp","bluetooth")])
