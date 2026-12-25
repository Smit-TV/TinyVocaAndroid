# NOTICE

Uchinoko LIFE Voice Models
音声モデル: うちのこLIFE公式ボイス (Uchinoko LIFE Voice Models)

This repository distributes chibi-tts voice model files.
`chibi-tts-sae-int4.gguf` contains the voices `yamato`, `mio`,
`lowyoung`, `kai`, `shi`, `masaki`, and `sae`.
`chibi-tts-masaki-int4.gguf` contains the voices `yamato`, `mio`,
`lowyoung`, `kai`, `shi`, and `masaki`.
`chibi-tts-suzu-int4.gguf` contains the voices `yamato`, `mio`, and `suzu`.
The Sae and Suzu files were trained separately; neither contains all voices.
Earlier files contain subsets of these voices.

When redistributing or using these models in an app, keep this NOTICE
and include the following credit where users can see it
(for example, in a license or credits screen):

```
音声モデル: うちのこLIFE公式ボイス (Uchinoko LIFE Voice Models)
https://github.com/uchinoko70/voice-park
chibi-tts (Apache-2.0): https://github.com/simulacra-inc/chibi-tts
```

- chibi-tts is licensed under the Apache License, Version 2.0.
  Source: https://github.com/simulacra-inc/chibi-tts
  Model: https://huggingface.co/simulacra-inc/chibi-tts
- `yamato` and `mio` are text-designed voices from chibi-tts.
- `lowyoung`, `kai`, `shi`, `masaki`, `suzu`, and `sae` are additional voices
  designed from text captions for Uchinoko LIFE. They are not recordings
  of, and do not imitate, any real person. They were created with the
  chibi-tts `add-voice` flow, using text-designed reference voices
  generated with irodori-cpu (Apache-2.0) / Irodori-TTS (MIT).

These files are distributed under the Apache License, Version 2.0.
See the `LICENSE` file in this repository for the full text.

Do not use these voices for impersonation of a real person without
consent, or for deceptive audio (misinformation, deepfakes).
