"""a Hebrew word begins with a letter, not with a vowel point"""
import json,unicodedata
from build_en import *
S=Search("he")
for k in ("en-words","en-names"):
    f=OUT/f"he-{k}.json"; r=json.loads(f.read_text()); n=[0,0,0.,0.]
    for x in r:
        s=x[2]
        if s and (unicodedata.category(s[0])[0]=="M" or s[:2] in("וֹ","וּ")):
            a=S.costs("א"+s,tgt(eng(x[0]))); n[0]+=1; n[2]+=x[3][0]; n[3]+=a[0]
            if a[0]<=x[3][0]+.05: n[1]+=1
            x[2]="א"+s; x[3]=a
    f.write_text(json.dumps(r,ensure_ascii=False)); print(k,n)
