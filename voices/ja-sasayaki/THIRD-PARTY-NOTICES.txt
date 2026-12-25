# THIRD-PARTY NOTICES

このアプリは、次のソフトウェア・データを利用しています（公開されているREADME・モデルカードの記載にもとづく）。

| 名前 | 作者 | ライセンス | 用途 |
|---|---|---|---|
| chibi-tts | Copyright 2026 Sakasegawa（simulacra-inc） | Apache License 2.0（コードと重み） | 日本語の音声合成モデル |
| chibi-runtime | Copyright 2026 Sakasegawa（simulacra-inc） | Apache License 2.0 | モデルをブラウザで動かすWebAssembly実行環境 |
| chibi-yomi | simulacra-inc | Apache License 2.0 | 文章の読みとアクセントの推定 |
| tiny-voca | Muhammed Nazeem (n4ze3m) | Apache License 2.0 | chibi-ttsの出発点となったコード |
| Irodori-TTS（v4.1-Small）と Semantic-DACVAE-Japanese-32dim | Aratako | MIT License | chibi-ttsの学習に使われた先生役の音声合成モデル |
| japanese-hubert-base-phoneme-ctc-v4 | （chibi-ttsの謝辞による） | Apache License 2.0 | chibi-ttsの学習データの品質確認 |
| torchfcpe | （chibi-ttsの謝辞による） | MIT License | 同上（ピッチ検出） |
| Qwen3-ASR-1.7B | Qwen | Apache License 2.0 | 同上（音声認識による確認） |
| Haqumei 0.12.4 | （chibi-ttsの謝辞による） | Apache License 2.0（辞書: naist-jdic, UniDic, Open JTalk は BSD-3-Clause） | 学習データの読み・アクセント |

詳細は各プロジェクトのページを見てください。

- https://github.com/simulacra-inc/chibi-tts
- https://github.com/simulacra-inc/chibi-runtime
- https://huggingface.co/simulacra-inc/chibi-tts

Apache License 2.0 の全文: 同梱の LICENSE（https://www.apache.org/licenses/LICENSE-2.0）

声（やまと・みお）は、テキストの説明文から先生役モデルで設計された合成音声で、実在の人物の声ではありません。

## 追加の声（ささやき・おねえさん）

「ささやき」「おねえさん」は、chibi-ttsの声の追加機能（add-voice）で3,500ステップ追加学習した声です（Apache License 2.0）。
Copyright 2026 Sakasegawa（追加の声のモデル）。ライセンス全文は同梱の LICENSE を見てください。
学習に使った録音は、制作者が利用を確認したものです。モデルは public/models/ に同梱しています（int4形式、読み込み時にSHA-256で検証）。

## 同梱しているファイル

`models/` に、次のファイルを変更せずに同梱しています（どちらも Apache License 2.0）。

- chibi-tts: `chibi-tts/chibi-runtime/chibi-tts-int4.gguf`（https://huggingface.co/simulacra-inc/chibi-tts 、revision f1d9706）
- chibi-yomi: `chibi-yomi/chibi-runtime/chibi-yomi-int4.gguf`、`chibi-yomi/words.tsv`（https://huggingface.co/simulacra-inc/chibi-yomi 、revision d76d99c）
