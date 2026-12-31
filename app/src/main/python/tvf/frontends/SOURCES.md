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
| ar_sa | oddadmix/tiny-voca-neural-saudi-code-switching | code/ of the model repo; English words by this app's dizione | Apache-2.0 |
| ar_lv | oddadmix/tiny-voca-neural-levantine-code-switching | code/ of the model repo; French words by eSpeak NG, without the published list of those met in training | Apache-2.0 |
| es_mv | github.com/ElMariones/mini-voz | same repo | Apache-2.0 |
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
| ur_v2 | oddadmix/tiny-voca-urdu-v2 at 7ce3b248 (converted) | code/tiny_voca of the model repo: text.py (eSpeak NG through ../espeakcli.py, a bounded cache), ur_normalize.py, ur_spacing.py, ur_lexicon.py and its word lists unchanged | Apache-2.0; ur_words.txt and ur_runons.txt: counts from FineWeb2 (ODC-By) and Urdu Wikipedia (CC BY-SA), licenses/ur_v2-NOTICE |
| el | ComputationalLinguisticsPlatform/tiny-voca-gr (converted) | the model repo | Apache-2.0 code, CC BY 4.0 weights |
| hi | RL10x/tiny-voca-hindi-5m (converted) | hindi_text/ and text.py of the model repo | Apache-2.0 code, CC BY 4.0 weights |
| te | JaiJaya/telugu-tiny-voca (converted) | the author's GitHub repo | Apache-2.0 |
| pl | cpral/MikolAI-Tyci-Tyci-4.53M-0.3-Polish-PL-TTS (converted), Damaon/slyszeglosy | src/wymowa of github.com/damaon/slyszeglosy | Apache-2.0 code; weights OpenMDW-1.1 (MikołAI) and CC BY-NC 4.0 (słyszę głosy) |
| bn | Xeven7/tiny-swara | the model repo | Apache-2.0 |
| sa | 77ethers/alpa | alpa/text.py of the model repo; numbers in words after indic-numtowords (AI4Bharat) | Apache-2.0; number words MIT |
| ml | Cyrax321/tui-voice-mini-ml | written here from the model's own tables of symbols, for eSpeak NG's Malayalam | Apache-2.0 |
| tr_cl | wite-tech/clarvia-tts-tiny | clarvia-phonemizer, the project's own package | Apache-2.0 |
| pt_bc | brenorb/tiny-broca | github.com/brenorb/tiny-broca | Apache-2.0 |
| pt_sf | semfence/tiny-voca-ptbr | github.com/SemFence/dizione-ptbr | Apache-2.0 code; weights and the pronunciation dictionary (MFA) CC BY 4.0 |
| fr_ym | ymelka/tiny-voca-french | the model repo | Apache-2.0; voice SW from the SIWIS corpus, CC BY 4.0 |
| de_kf | SebastianBodza/Kartoffel-TinyVoca-Nano | the German dizione of the model repo; its dictionary comes with the voice and is searched in the file | Apache-2.0 code, CC BY 4.0 weights |
| de_er | apptor/Erdapfel-TinyVoca (converted, its two models joined into one) | de_kf with austrian.py of the model repo; the dictionary is the one of de_kf | Apache-2.0 code, CC BY 4.0 weights |
| de_ap, de_at | apptor/apptor-tiny-tts, apptor/apptor-tiny-tts-at | tinyvoca/ of the model repos; the reading model is the package de-g2p | Apache-2.0 |
| de_fr | Fraunhofer-IEM/tiny-voca-de-en | written for this app, on top of de_ap; the dictionary is the package de-words, from Phony's german.lex (MFA German dictionary 3.0.0, CC BY 4.0) | Apache-2.0 (model); see licenses/de_fr-NOTICE |
| it_lc | github.com/carbogninalberto/tiny-voca-it | same repo; numbers and addresses by it | Apache-2.0 |
| tr_ze | erkint/zerre-tts | github.com/erkinemreta1/zerre-tts; numbers by tr | Apache-2.0, notice in licenses/tr_ze-NOTICE |
| ar_ab | abdullah/tiny-voca-ar-v2 | code/ of the model repo; vowel marks by CATT, the package ar-diacritizer | Apache-2.0 |
| ar_cs | oddadmix/tiny-voca-arabic-code-switching | code/ of the model repo; English words by this app's dizione | Apache-2.0 |
| ja_ga | gachimoto/tiny-voca-ja | written for this app; readings by chibi-yomi as for ja_ch, sounds as in experiments/frontend-swap/oj_frontend.py of github.com/gachimoto-code/tiny-voca-ja | Apache-2.0 |
| ja_ms | WariHima/Mean-Style_Tiny-VOCA (converted, scripts/convert_mean_style.py) | written for this app; readings by chibi-yomi as for ja_ch, accents laid out as in src/tiny_voca/japanese.py of the model repo | the project: Apache-2.0; the voices: CC BY-SA 4.0 |
| arz | oddadmix/tiny-voca-neural-egyptian-code-switching | code/ of the model repo; changed: its eSpeak NG fork is the library libespeak-arz.so and not a program, its lexicon is searched in one file (package arz-g2p, scripts/convert_egyptian.py); signs, addresses, units and letter names are written here; English words by this app's dizione | Apache-2.0; the fork and its data GPL-3.0 |
| es_al | FranciscoCarlosErra/alpa-es (converted) | alpa/text.py of the model repo; numbers and dates by es and es_mv, addresses and spelling written here | Apache-2.0; recordings CC BY-SA 4.0 (OpenSLR 61) |
| da | gowombat/tiny-voca-da | the model repo; danish_g2p.py (ONNX instead of PyTorch) and adapter.py written here; the dictionary and the reading model are the package da-g2p | Apache-2.0; NST dictionary CC0 1.0; DeepPhonemizer MIT |
| ja_ch | simulacra-inc/chibi-tts, tlano/chibi-tts-torano, imaminet/chibi-tts-mimi, gincho19/menene-chibi-tts, pipolll/chibi-tts-shitora, tecra-H/chibi-tts-professor-c, AILogDev/chibi-tts-ailog, github.com/uchinoko70/voice-park at 9d3fbee1 (fuuka and sin: release v1.6.0), github.com/sorafjah/tts at 272e38cb (all converted) | text.py of github.com/simulacra-inc/chibi-tts; yomi.py and words.py are text.py and words.py of github.com/simulacra-inc/chibi-yomi; reader.py (its infer.py for ONNX) and adapter.py written here; the reading model is the package ja-yomi | Apache-2.0 |
| zh_so | songLucasXXX/tiny-voca-zh (converted) | the model repo; numbers, signs and Latin letters, and the word splitter, by zh | Apache-2.0 |
| zh_wa | Eddylin03/tiny-voca-zh-warm and github.com/xiaoliukuailiu/tiny-voca-zh (converted) | the code of the second with the patch of the first; numbers, signs and Latin letters by zh | Apache-2.0 |
| zh_al | AllenReder/tiny-voca-chinese (converted) | the model repo, with tone_sandhi.py and char_convert.py of PaddleSpeech; numbers, signs, Latin letters and the word splitter by zh; tags.txt from jieba's dictionary (scripts/make_zh_tags.py) | Apache-2.0; tags.txt MIT; notice in licenses/zh_al-NOTICE |
| fa_od | oddadmix/tiny-voca-persian (converted) | code/ of the model repo; the reading model is the package fa-g2p | Apache-2.0 |
| uz_na | repli-ai/nano-uzbek-tts (converted) | the model repo; numbers in words by uz | Apache-2.0 |
| indic, ta, kn, mr, pa, or, sd, mni | RL10x/tiny-voca-indic-30m (converted, weights stored as 16-bit numbers) | tiny_voca/text_m22.py of the model repo, only what these seven languages need; the Marathi rules are Epitran's, number words made once with indic-numtowords (AI4Bharat) | CC BY 4.0; tiny-voca Apache-2.0; Epitran and indic-numtowords MIT |
| ckb, ku, kurdish | github.com/AsoSoft/AsoSoft-Library-py, commit 329390f1 | asosoft_g2p.py: its G2P.py without the parts not used, and its two tables; the rest is written here | MIT (AsoSoft); front end ours |
| be | archivartaunik/SmallBE_TTS (7 voices) and archivartaunik/SmallBE_TTS_Advanced (2 voices) | written here in Python after the text code of SmallBE_TTS_Advanced (BelVoice); BelG2P is its JavaScript, in assets/js (run by JsFrontEnd.kt); the dictionaries and the stress model are the package be-g2p | LGPL-3.0; weights MIT (7 voices) and CC BY-NC 4.0 (Advanced) |
| bg | monydochev/bgmtts3-fast (joined into one ONNX model) | the published package bgmtts3-fast 0.2.0, only what reading needs; the stress model and word lists come with the voice | code MIT; weights CC BY 4.0, from Kartoffel-TinyVoca (Sebastian Bodza) |
| fi | github.com/Zokker1/tiny-voca-fi-v4 (converted) | tiny_voca/text.py of the project | Apache-2.0 |
| hansda, bn_ha, gu_ha, hi_ha, ml_ha | Hansda/bengali-, gujarati-, hindi- and malayalam-voice-compact (converted) | written here after github.com/DarvinX/multilingual-browser-tts: eSpeak NG as in its word lists; Bengali by the published word list and reading model, which come with the voice | Apache-2.0; Bengali word list by Google, CC BY 4.0 |
| ar_jt | Jata-AI/Jata-Talk-Mini (split into two ONNX models) | arabic.py, text.py and the numbers of speak.py of the model repo | CC BY-NC 4.0, not for commercial use |
| nl_dm | github.com/dennismaij/tiny-voca-multilingual | tiny_voca/text.py of the project; numbers and short forms by nl | Apache-2.0 |
| ur_ro | zafar205/tiny-urdu-tts-4.5-million-parameters | written here: only the model's list of symbols; Urdu letters are read by ur | front end ours; weights Apache-2.0, recordings CC BY-NC 4.0 |
| zh_fx | github.com/feixiao/tiny-voca-zh | text.py and g2p.py of the project; numbers and signs by zh | Apache-2.0 |
| zh_po | datmt24/pocket-voices, Chinese | its JavaScript front end, in assets/js | Apache-2.0, see vi-ko-ja-THIRD_PARTY_LICENSES.md |
| zh_mx | github.com/huyyxy/tiny-voca-mix at 16cab1f2 | zh_text.py and reading_rules.py of the project; numbers and signs by zh and zh_al, English words by this app's dizione | Apache-2.0, notice in licenses/zh_mx-NOTICE.md |
| es_la | github.com/EmmanuelRiveros/tiny-voca-es-419 at 7adb328f | es/frontend_es.py of the project (text.py here); numbers, addresses and spelling by es_al | Apache-2.0 |
| es_lt | marcosmaceo/tiny-voca-es with the two voices of github.com/LutheranInstitute/tiny-voca-latam at be591607 | written here: es with Latin American sounds | model Apache-2.0; the two voices GPL-3.0-or-later |
| bn_sh | github.com/muhib-karim/shobdo at 291a56ec | text.py, phonology_v2.json and the folder norm of the project; signs, addresses and English words the project does not have are written out here | Apache-2.0 |
| ar_hb | github.com/BenkadourKhaled/tiny-voca, branch arabic-halabi-f2 at eb56e31f | arabic_text.py of the project (text.py here); vowel marks by CATT, the package ar-diacritizer, as for ar_ab | Apache-2.0; recordings CC BY 4.0 (Arabic Speech Corpus, Nawar Halabi) |
| ar_hd | github.com/famashines/hadith-tts at 0fd6e0c9 (0.3.1) | frontend.py and phones.py of the project; vowel marks by CATT, the package ar-diacritizer, as for ar_ab | Apache-2.0; notice in licenses/ar_hd-NOTICE |
| es_mx | github.com/larsboesen-prog/tiny-speech at 93b7e67c (converted) | written here in Python after lang/es/ipa.js and engines/bilingual.js of the project; numbers, addresses and spelling by es_al | Apache-2.0; notice in licenses/es_mx-NOTICE |
| zh_yq | github.com/SwufeFox/chibi-cn-tts at 2db3dded (converted) | text.py of the project without its reading model; the word splitter, numbers, signs and Latin letters by zh | Apache-2.0; notice in licenses/zh_yq-NOTICE |
| en_au, en_em, es_au, pt_au | github.com/lucasavila00/aula-voice at 25f948d4 | written here, through aula/: there spanish.py, portuguese.py, espeak.py and kokoro_vocab.json of the project, and its symbols.py without the three lines about choice.py. The project's reading networks are not used. English words by dizione and eSpeak NG, Spanish numbers and signs by es_al, Portuguese ones by pt_sf | Apache-2.0; notice in licenses/aula-NOTICE |
| small, sr, es_sm, fr_sm, de_sm, ar_sm, zh_sm, ../small_ru.py | github.com/andrijaster/small_tts, release v1.0 (converted) | all written here, none of its code is used (its licence, PolyForm Noncommercial, does not go with this app's): the names of the model's 151 sounds; Serbian from its spelling, with the accents of the package sr-accents; the other languages read by es, fr_ym, de_fr, ar_ab, zh_yq and the Russian front end; English by the app's own | front ends ours; weights free for non-commercial use only (MODEL_LICENSE.md); accents CC BY-SA 4.0 |
| uz_ga | islomov/gapi-uz-gapiring-nano-v1 | written here: its symbols are the letters; words by uz_na | front end ours; weights CC BY 4.0 |
| ja_ch also reads for | github.com/limura/NovelSpeaker-VoiceCatalog, 59 voices; tecra-H/chibi-tts-female-professor-c (converted) | nothing new | Apache-2.0; CC BY 4.0 |
| id | kudaliar/tiny-voca-id at 337fd301 | text.py is frontend_id.py of the model repo, tokenisasi.py is that of github.com/0xNoramiya/tiny-voca-id at 265d89e5, both unchanged; adapter.py written here | Apache-2.0; notice in licenses/id-NOTICE |
| th | Eggchad/xajja-tts at fc65fda9 (converted with scripts/convert_xajja.py) | normal.py, syllables.py and latin.py are its reader code/tinyfront (Rust) in Python, compared with the original on its 59,345 words and 118,000 made-up texts; adapter.py written here. spoken.py is js/manner.mjs of Eggchad/xajja-1-kangwan at 03788261 in Python, for the voices Kangwan and Anu, compared with the original on 60,001 texts. The list of words comes with the voice, or as the package th-words | Apache-2.0; list of words CC BY-SA 4.0; notice in licenses/th-NOTICE |
| zh_cz | github.com/vorojar/chibi-zh at 051b5760 (converted with scripts/convert_chibi.py and the project's own list of symbols) | written here: its symbols by zh_yq | Apache-2.0 |
| ml_ja | github.com/AslamSDM/malayalam-tiny-voca at 60590456 of its model page (converted with the author's export program; its input "formant" is fixed by scripts/fixed_input.py) | written here after malayalam.py of the project: eSpeak NG, word by word, through hansda; phones.json is the author's list of the sounds the voice has learned. Same symbols as the author's program on 407 texts | program Apache-2.0; weights CC BY-SA 4.0 |
| zh_mi | kevinzhow/mili-tts at 2ce03313 | written here: the text is read by zh_yq, and its sounds are written with this model's symbols; the project's own reader (Rust) is not used | program Apache-2.0; weights: Tsukuyomi-chan Corpus Terms |
| chinese_words.py | written here | words that pypinyin reads wrongly, for all Chinese front ends | ours |
| ne, ne_bi | github.com/NikitHamal/Sakhiya at 6ac37e8, the NVDA add-on's folder sakhiya/text | reader.py is its __init__.py, the other files are its own with small changes; the list of English words comes with the voices; adapter.py written here. The parts lengths.onnx and vocoder.onnx of the voices are made by scripts/make_sakhiya_sound.py after docs/tts.js and docs/laya_sf.js (MIT) | reader GPL-2.0-or-later, text in licenses/ne-LICENSE; the rest MIT, licenses/ne-MIT.txt; weights: Sakhiya Preview Model License 2.0, not for commercial use, the files unchanged |
| ../voca_ru.py | SuhEugene/voca-ru | written here after the description of the model: eSpeak NG's sounds, stress by the app's Russian front end | front end ours; weights Apache-2.0, for personal and research use |

`adapter.py` in a folder is ours: it gives the published code the functions api.py calls. Left out as
unused: a lexicon path taken from the environment (gu), the second reading method and its downloads (he).
"Converted": the authors publish PyTorch weights and no ONNX model; the app downloads an ONNX copy with the same
weights from this project's `voices` branch, where each folder names its source and licence. The notices and licences are in
`licenses/`.

Not added: Malay and the Kurmanji, Turkish and Korean models without a licence, and models for research only.
