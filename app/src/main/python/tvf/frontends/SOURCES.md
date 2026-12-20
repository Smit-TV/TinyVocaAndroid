# Text front ends of other languages

Each folder is the text front end published with one tiny-voca model, copied unchanged except
where marked "Tiny Voca Fast:". Each was read before it was added: no network access, no programs
run (the espeak-ng program call is answered by espeakcli.py from the eSpeak NG library), no eval or
exec, no files written. Its fingerprint is checked against the model's model.json before use.

| Folder | Model (Hugging Face) | Front end source | License |
|---|---|---|---|
| fr | DanielSuncost/tiny-voca-fr | github.com/DanielSuncost/tiny-voca-fr | Apache-2.0 |
| es | marcosmaceo/tiny-voca-es | github.com/stdevMac/tiny-voca | Apache-2.0 |
| nl | xxy998/tiny-voca-nl | github.com/tetsuo/tiny-voca-nl | Apache-2.0 |
| tr | oddadmix/tiny-voca-turkish | code/ of the model repo, rev 857b4d0 | Apache-2.0 |
| si | eminduperera/tiny-voca-sinhala | github.com/Emindu/tiny-voca-sinhala | GPL-3.0 |
| lg | henryhale/tiny-voca-lg | github.com/henryhale/tiny-voca-lg | Apache-2.0 code, CC BY-SA 4.0 weights |
