# Text front ends of other languages

Each folder is the text front end published with one tiny-voca model, copied unchanged except
where marked "Tiny Voca Fast:". Each was read before it was added: no network access, no programs
run (the espeak-ng program call is answered by espeakcli.py from the eSpeak NG library), no eval or
exec, no files written. Its fingerprint, where the model has one, is checked against the model's model.json before use.

| Folder | Model (Hugging Face) | Front end source | License |
|---|---|---|---|
| fr | DanielSuncost/tiny-voca-fr | github.com/DanielSuncost/tiny-voca-fr | Apache-2.0 |
| es | marcosmaceo/tiny-voca-es | github.com/stdevMac/tiny-voca | Apache-2.0 |
| nl | xxy998/tiny-voca-nl | github.com/tetsuo/tiny-voca-nl | Apache-2.0 |
| tr | oddadmix/tiny-voca-turkish | code/ of the model repo, rev 857b4d0 | Apache-2.0 |
| si | eminduperera/tiny-voca-sinhala | github.com/Emindu/tiny-voca-sinhala | GPL-3.0 |
| lg | henryhale/tiny-voca-lg | github.com/henryhale/tiny-voca-lg | Apache-2.0 code, CC BY-SA 4.0 weights |
| ar | oddadmix/tiny-voca-arabic-v2.1 | code/ of the model repo | Apache-2.0 |
| pt_br | Haple/tiny-voca-ptbr-kokoro | tiny_voca_ptbr/ of the model repo | Apache-2.0 |
| pt_pt | joserui/tiny-voca-pt-pt | github.com/joseruimemory/tiny-voca-pt-pt, pronuncia-pt 0.4 | Apache-2.0; spelling tables MPL-1.1 |
| de | github.com/marselnenaj/tiny-voca-de | same repo | Apache-2.0 |
| it | github.com/OfficinePixel/vocina | same repo; g2p_it.js rewritten in Python | Apache-2.0; Wiktionary table CC BY-SA 4.0 |
| gu | github.com/YashDayani/gujarati-tts | same repo | Apache-2.0 code, CC BY-SA 4.0 weights |
| he | github.com/buzagloidan/tiny-voca-he | same repo; the reading model is the package he-g2p (renikud) | Apache-2.0; reading model CC BY 4.0 |
| zh | github.com/ValueMoonLab/qora-voca-zh | same repo; words.py is jieba's splitter, pypinyin gives the readings | Apache-2.0; jieba and pypinyin MIT |
| mg | darioooooo0o/malagasy-tts-mgvoca | the model repo | Apache-2.0 |
| sw | adoamesh/tiny-voca-swahili | written here from the model's own description and test cases | Apache-2.0 code, CC BY-SA 4.0 weights |
| fa | mehdi-hf/tiny-ava | github.com/mallahyari/tiny-ava, rewritten from Kotlin; the reading model is the package fa-g2p | Apache-2.0 code, CC BY 4.0 weights, reading model MIT |
| vi | datmt24/pocket-voices | tiny_voca_vi of tiny-voca-vi | Apache-2.0; English words CMUdict |
| ko, ja | datmt24/pocket-voices | JavaScript, unchanged, in assets/js (run by JsFrontEnd.kt) | Apache-2.0 |
| kk | this project's `voices` branch (CC BY 4.0, trained on ISSAI KazakhTTS) | written here (tvf/kazakh.py) | Apache-2.0 |
| uz | Inomjonov/tiny-voca-uzbek-navoiy (converted) | the model repo | Apache-2.0 |
| ur | oddadmix/tiny-voca-urdu (converted) | code/ of the model repo | Apache-2.0 |
| el | ComputationalLinguisticsPlatform/tiny-voca-gr (converted) | the model repo | Apache-2.0 code, CC BY 4.0 weights |
| hi | RL10x/tiny-voca-hindi-5m (converted) | hindi_text/ and text.py of the model repo | Apache-2.0 code, CC BY 4.0 weights |
| te | JaiJaya/telugu-tiny-voca (converted) | the author's GitHub repo | Apache-2.0 |
| pl | cpral/MikolAI-Tyci-Tyci-4.53M-0.3-Polish-PL-TTS (converted) | src/wymowa of github.com/damaon/slyszeglosy | Apache-2.0 code, OpenMDW-1.1 weights |
| bn | Xeven7/tiny-swara | the model repo | Apache-2.0 |
| sa | 77ethers/alpa | alpa/text.py of the model repo; numbers in words after indic-numtowords (AI4Bharat) | Apache-2.0; number words MIT |
| ml | Cyrax321/tui-voice-mini-ml | written here from the model's own tables of symbols, for eSpeak NG's Malayalam | Apache-2.0 |
| be | archivartaunik/SmallBE_TTS (7 voices) and archivartaunik/SmallBE_TTS_Advanced (2 voices) | written here in Python after the text code of SmallBE_TTS_Advanced (BelVoice); BelG2P is its JavaScript, in assets/js (run by JsFrontEnd.kt); the dictionaries and the stress model are the package be-g2p | LGPL-3.0; weights MIT (7 voices) and CC BY-NC 4.0 (Advanced) |

`adapter.py` in a folder is ours: it gives the published code the functions api.py calls. Left out as
unused: a lexicon path taken from the environment (gu), the second reading method and its downloads (he).
"Converted": the authors publish PyTorch weights and no ONNX model; the app downloads an ONNX copy with the same
weights from this project's `voices` branch, where each folder names its source and licence. The notices and licences are in
`licenses/`.

Not added: Malay (no clear licence), Danish (its reading model is 105 MB of PyTorch), the 30M Indic model
(no published text front end), Finnish (an experiment).
