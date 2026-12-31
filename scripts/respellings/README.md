# Dictionaries of respelled words

These scripts make the dictionaries of the kind `respell` (`*-english-words`, `*-english-names`). Such a dictionary says
for a word how to spell it so that the voices of a language read it right (for example `find` is `файнд` for a Kazakh voice).
The app replaces the words before its text front end (`tvf/respell.py`).

* `build_en.py LANG` finds, for every English word, the spelling with which the app's own front ends give sounds closest to the English ones.
* `pack.py` writes the `.tvd` files and their entries for `index.json`.
* `listen.py` counts how many English words a speech recognizer understands with and without a dictionary. A dictionary without a gain is
  not published: `LEFT_OUT` in `pack.py`.

Needed: the voice packages (`TVF_VOICES`, as in `tests/test_frontends.py`), and in `build/respellings/src` the wheel of wordfreq 3.1.1
(`wordfreq.whl`) and WikiPron's `data/scrape/tsv` at commit d282e848a211ea31cfd730f0ced8bc8cdab9e83d (`wp/`). Word lists of languages
that wordfreq lacks are counted from Wikipedia dumps (`wk_LANG.bz2`).

## Words of the language itself

`native*.py` make the dictionaries `*-native-words`: words that a voice says otherwise than free pronunciation dictionaries do.

* `native.py` learns from thousands of words how a source's notation maps to the symbols of a front end, and finds the words that break a rule
  which nearly all the others keep.
* `native_fix.py LANG` looks for a spelling (one to three changed letters) with which every front end of the language says such a word as the
  sources do, without a change for those that were right already.
* `native_zh.py` does it for Chinese characters with several readings.
* `native_pack.py` writes the `.tvd` files; words that were wrong when read through are in `DROP`.
* `native_listen.py` lets a speech recognizer compare.

Needed in `build/respellings/native/src`: `mfa/` (dictionaries of https://github.com/MontrealCorpusTools/mfa-models at commit
9cbc4c96af41b8a0acbd98eb75888839af9f1e17), `ipa/` (data of https://github.com/open-dict-data/ipa-dict), `goog/bn.tsv`, `goog/si.tsv` (lexicons of
https://github.com/google/language-resources) and `oth/pinyin.txt` (large_pinyin.txt of https://github.com/mozillazg/phrase-pinyin-data).
