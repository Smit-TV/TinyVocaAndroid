# English reading fixes over dizione

`engine.py`, `morphology.py` and `normalize.py` replace the files of the same name in dizione commit
8cd889e4de7be6bd1dd2e6891344a0729fa14dd4 (https://github.com/n4ze3m/dizione, Apache-2.0, Muhammed Nazeem) when
Tiny Vanya reads English. They are the files of
[oddadmix/tiny-voca-english](https://huggingface.co/oddadmix/tiny-voca-english) `code/dizione/` (02.12.2026, Apache-2.0),
with a two-line notice added at the top of each. The phoneme set is unchanged:

- "re-run", "inter-city"; compounds with a plural second half ("wagonways")
- two capitals are spelled ("MS", "CT") unless they are a word ("OK", "OH"); RAF, SAS, UPS
- "March 20" = "March twenty"; "in 1066"; "1939-45"; "10-20%"; "3-4pm"; "at 7.15"
- "a $5 fee" = "five dollar fee"; 6'2" and 5ft 6in; "4x4", "1920x1080"; "c. 1500"
- initials ("John F. Kennedy" has no sentence stop); "St Heliers" = saint; Roman numerals up to XXV, "Elizabeth II's",
  "World War I"; "he/she"; "pp. twelve"; capitalized names that look like chat forms ("Ty", "Ur")

The installed dizione stays the dependency and its fingerprint stays in the model files: the fixes are a reading
step at synthesis, like the Russian synthesis hints. `bilingual.py` loads these three files in place of dizione's
own, with dizione's other modules, and refuses to if the installed dizione is not the commit above.
