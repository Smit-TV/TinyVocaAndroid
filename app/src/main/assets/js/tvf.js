// Tiny Voca Fast for Android: Korean, Japanese and Chinese text as model inputs, with the published front ends
// (ko/, ja/, zh_po/: datmt24/pocket-voices, unchanged). Runs in Android's JavaScript sandbox (JsFrontEnd.kt).
// tvfRead(language, text) returns JSON {ids, tones, places}. Belarusian (be/: BelG2P) takes JSON {text, grammar}, the
// words' entries of its dictionary (python/tvf/frontends/be/adapter.py), and returns JSON {ipa}.
globalThis.tvfRead = function (language, text) {
  "use strict";
  if (language === "be") {
    const asked = JSON.parse(text);
    globalThis.belg2pGrammar = asked.grammar;
    return JSON.stringify({ ipa: TinyVocaBeG2P.phonemizeIPA(asked.text) });
  }
  if (language === "ja") {
    const spoken = TinyVocaJaNormalize.normalize(text);
    const t = TINYVOCA_JA_G2P.tokensFromPhones(TINYVOCA_JA_G2P.g2p(spoken), spoken);
    return JSON.stringify({ ids: t.phoneme_ids, tones: t.tone_ids, places: t.syl_pos });
  }
  if (language === "zh_po") {
    const spoken = TinyVocaZhNormalize.normalize(text);
    const t = TinyVocaZhG2P.tokensFromPhones(TinyVocaZhG2P.g2p(spoken), spoken);
    return JSON.stringify({ ids: t.phoneme_ids, tones: t.tone_ids, places: t.syl_pos });
  }
  const K = TinyVocaKoG2P;
  const consonant = new Set(K.CONSONANTS);
  const symbols = ["<bos>"], places = [3];
  let word = false;
  for (const item of K.g2p(TinyVocaKoNormalize.normalize(text))) {
    if (typeof item === "string") {
      symbols.push(item);
      places.push(3);
      word = false;
      continue;
    }
    if (word) {
      symbols.push("<sp>");
      places.push(3);
    }
    for (let i = 0; i < item.length; i++) {
      // the place in the syllable: 0 first consonant, 1 glide or vowel, 2 last consonant (no vowel after it; ŋ always)
      const last = consonant.has(item[i]) &&
        (item[i] === "ŋ" || i + 1 === item.length || consonant.has(item[i + 1]));
      symbols.push(item[i]);
      places.push(!consonant.has(item[i]) ? 1 : last ? 2 : 0);
    }
    word = true;
  }
  symbols.push("<eos>");
  places.push(3);
  return JSON.stringify({ ids: symbols.map((s) => K.SYMBOLS.indexOf(s)), tones: symbols.map(() => 0), places });
};
