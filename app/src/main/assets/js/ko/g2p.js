// Deterministic Standard Seoul Korean G2P (browser / Web Worker / CommonJS).
// Implements Standard Pronunciation Rules (표준발음법) over normalized Hangul text.
// Must produce bit-for-bit identical output to src/tiny_voca_vi/frontends/ko/g2p.py.
// Contract: docs/ko_frontend_spec.md.
(function (root) {
  "use strict";

  const SPECIALS = ["<pad>", "<bos>", "<eos>", "<sp>", ",", ".", "?", "!", ";", ":", "—"];
  const PUNCTUATION = new Set([",", ".", "?", "!", ";", ":", "—"]);

  const CONSONANTS = [
    "p", "t", "k", "tɕ",
    "p͈", "t͈", "k͈", "tɕ͈",
    "pʰ", "tʰ", "kʰ", "tɕʰ",
    "s", "s͈", "h",
    "m", "n", "ŋ", "l",
    "p̚", "t̚", "k̚",
  ];
  const VOWELS = ["i", "e", "ɛ", "a", "ʌ", "o", "u", "ɯ"];
  const GLIDES = ["j", "w", "ɰ"];
  const RESERVED = Array.from({ length: 16 }, (_, n) => "<r" + String(n).padStart(2, "0") + ">");
  const SYMBOLS = SPECIALS.concat(CONSONANTS, VOWELS, GLIDES, RESERVED);
  const PHONE_SET = new Set(CONSONANTS.concat(VOWELS, GLIDES));

  // -------------------------------------------------------------------------
  // Hangul Unicode decomposition / composition tables
  // -------------------------------------------------------------------------

  const HANGUL_BASE = 0xac00;
  const HANGUL_END = 0xd7a3;

  const CHOSEONG = [
    "ㄱ", "ㄲ", "ㄴ", "ㄷ", "ㄸ", "ㄹ", "ㅁ", "ㅂ", "ㅃ",
    "ㅅ", "ㅆ", "ㅇ", "ㅈ", "ㅉ", "ㅊ", "ㅋ", "ㅌ", "ㅍ", "ㅎ",
  ];
  const JUNGSEONG = [
    "ㅏ", "ㅐ", "ㅑ", "ㅒ", "ㅓ", "ㅔ", "ㅕ", "ㅖ", "ㅗ", "ㅘ", "ㅙ",
    "ㅚ", "ㅛ", "ㅜ", "ㅝ", "ㅞ", "ㅟ", "ㅠ", "ㅡ", "ㅢ", "ㅣ",
  ];
  const JONGSEONG = [
    "", "ㄱ", "ㄲ", "ㄳ", "ㄴ", "ㄵ", "ㄶ", "ㄷ", "ㄹ", "ㄺ", "ㄻ", "ㄼ",
    "ㄽ", "ㄾ", "ㄿ", "ㅀ", "ㅁ", "ㅂ", "ㅄ", "ㅅ", "ㅆ", "ㅇ", "ㅈ", "ㅊ",
    "ㅋ", "ㅌ", "ㅍ", "ㅎ",
  ];

  function makeIndex(arr) {
    const m = Object.create(null);
    for (let i = 0; i < arr.length; i++) m[arr[i]] = i;
    return m;
  }

  function makeMap(obj) {
    const m = Object.create(null);
    const keys = Object.keys(obj);
    for (let i = 0; i < keys.length; i++) m[keys[i]] = obj[keys[i]];
    return m;
  }

  const CHO_IDX = makeIndex(CHOSEONG);
  const JUNG_IDX = makeIndex(JUNGSEONG);
  const JONG_IDX = makeIndex(JONGSEONG);

  const ONSET_IPA = makeMap({
    "ㄱ": "k", "ㄲ": "k͈", "ㄴ": "n", "ㄷ": "t", "ㄸ": "t͈",
    "ㄹ": "l", "ㅁ": "m", "ㅂ": "p", "ㅃ": "p͈", "ㅅ": "s",
    "ㅆ": "s͈", "ㅇ": "", "ㅈ": "tɕ", "ㅉ": "tɕ͈", "ㅊ": "tɕʰ",
    "ㅋ": "kʰ", "ㅌ": "tʰ", "ㅍ": "pʰ", "ㅎ": "h",
  });

  const VOWEL_IPA = makeMap({
    "ㅏ": ["a"], "ㅐ": ["ɛ"], "ㅑ": ["j", "a"], "ㅒ": ["j", "ɛ"],
    "ㅓ": ["ʌ"], "ㅔ": ["e"], "ㅕ": ["j", "ʌ"], "ㅖ": ["j", "e"],
    "ㅗ": ["o"], "ㅘ": ["w", "a"], "ㅙ": ["w", "ɛ"], "ㅚ": ["w", "e"],
    "ㅛ": ["j", "o"], "ㅜ": ["u"], "ㅝ": ["w", "ʌ"], "ㅞ": ["w", "e"],
    "ㅟ": ["w", "i"], "ㅠ": ["j", "u"], "ㅡ": ["ɯ"], "ㅢ": ["ɰ", "i"],
    "ㅣ": ["i"],
  });

  const CODA_IPA = makeMap({
    "ㄱ": "k̚", "ㄴ": "n", "ㄷ": "t̚", "ㄹ": "l",
    "ㅁ": "m", "ㅂ": "p̚", "ㅇ": "ŋ",
  });

  const TENSE = makeMap({ "ㄱ": "ㄲ", "ㄷ": "ㄸ", "ㅂ": "ㅃ", "ㅅ": "ㅆ", "ㅈ": "ㅉ" });
  const ASPIRATE = makeMap({ "ㄱ": "ㅋ", "ㄷ": "ㅌ", "ㅈ": "ㅊ" });
  const NASALIZE = makeMap({ "ㄱ": "ㅇ", "ㄷ": "ㄴ", "ㅂ": "ㅁ" });

  const NEUTRALIZE_CODA = makeMap({
    "ㄲ": "ㄱ", "ㅋ": "ㄱ",
    "ㅅ": "ㄷ", "ㅆ": "ㄷ", "ㅈ": "ㄷ", "ㅊ": "ㄷ", "ㅌ": "ㄷ", "ㅎ": "ㄷ",
    "ㅍ": "ㅂ",
  });

  const DOUBLE_CODA_LIAISON = makeMap({
    "ㄳ": ["ㄱ", "ㅆ"],
    "ㄵ": ["ㄴ", "ㅈ"],
    "ㄶ": ["", "ㄴ"],
    "ㄺ": ["ㄹ", "ㄱ"],
    "ㄻ": ["ㄹ", "ㅁ"],
    "ㄼ": ["ㄹ", "ㅂ"],
    "ㄽ": ["ㄹ", "ㅆ"],
    "ㄾ": ["ㄹ", "ㅌ"],
    "ㄿ": ["ㄹ", "ㅍ"],
    "ㅀ": ["", "ㄹ"],
    "ㅄ": ["ㅂ", "ㅆ"],
  });

  const SIMPLE_CLUSTER_DROP = makeMap({
    "ㄳ": "ㄱ", "ㄶ": "ㄴ", "ㄽ": "ㄹ", "ㄿ": "ㅂ", "ㅀ": "ㄹ", "ㅄ": "ㅂ",
  });

  const UNAMBIG_VERB_ENDINGS = [
    "다", "고서", "고도", "고는", "고야", "지만", "지요", "죠",
    "자고", "자마자", "도록", "던", "던데", "더니", "더라", "더라도",
    "거든", "거나", "거니", "겠", "습", "잖아",
  ];

  const PURE_NASAL_VERB_STEMS = new Set([
    "남", "담", "숨", "넘", "심", "품", "뿜",
    "더듬", "다듬", "머금", "보듬",
    "껴안", "끌어안", "되감", "휘감", "갈아신", "뛰어넘",
  ]);
  const BARE_VERB_ENDINGS = new Set(["고", "지", "게", "자"]);

  const PARTICLE_TAILS = [
    "에서", "으로", "까지", "부터", "처럼", "보다", "마저", "조차", "밖에",
    "이다", "이야", "이에요", "예요", "이었", "였", "이라", "이나", "이며", "이고", "이지", "인", "일",
    "들이", "들은", "들을", "들도", "들과", "들에", "들로", "들",
    "이", "가", "은", "는", "을", "를", "도", "만", "에", "로", "과", "와", "의", "야", "다", "라",
  ];

  const SALM_PARTICLE_PREFIXES = [
    "도", "과", "만", "까지", "조차", "밖에", "처럼", "보다", "부터", "마저",
  ];

  const L_TENSE_ENDINGS = new Set([
    "수록", "지라도", "지언정", "진대", "밖에", "걸", "걸요", "게", "게요",
  ]);
  const EUL_JI_ENDINGS = new Set(["지", "지도", "지는"]);

  const NATIVE_TENS = new Set([
    "열", "스물", "서른", "마흔", "쉰", "예순", "일흔", "여든", "아흔",
  ]);
  const NATIVE_Y_UNITS = new Set(["여섯", "일곱", "여덟"]);

  // Curated exceptions table — must stay identical to src/tiny_voca_vi/frontends/ko/data/exceptions.json
  const EXCEPTIONS_DATA = {"stems":{"효과":"효꽈","성과":"성꽈","사건":"사껀","성격":"성껵","조건":"조껀","안건":"안껀","요건":"요껀","관건":"관껀","김밥":"김빱","비빔밥":"비빔빱","볶음밥":"볶음빱","문법":"문뻡","헌법":"헌뻡","민법":"민뻡","형법":"형뻡","상법":"상뻡","불법":"불뻡","어법":"어뻡","화법":"화뻡","수법":"수뻡","기법":"기뻡","용법":"용뻡","세법":"세뻡","교수법":"교수뻡","한자":"한짜","문자":"문짜","성적":"성쩍","평가":"평까","물가":"물까","원가":"원까","단가":"단까","정가":"정까","저가":"저까","초점":"초쩜","관점":"관쩜","장점":"장쩜","단점":"단쩜","쟁점":"쟁쩜","시점":"시쩜","기점":"기쩜","중점":"중쩜","맹점":"맹쩜","오점":"오쩜","요점":"요쩜","인권":"인꿘","주권":"주꿘","여권":"여꿘","정권":"정꿘","증권":"증꿘","채권":"채꿘","상권":"상꿘","물권":"물꿘","판권":"판꿘","전권":"전꿘","성질":"성찔","본질":"본찔","음질":"음찔","물질":"물찔","물자":"물짜","산길":"산낄","밤길":"밤낄","눈길":"눈낄","물길":"물낄","길가":"길까","강가":"강까","손등":"손뜽","발등":"발뜽","손바닥":"손빠닥","발바닥":"발빠닥","땅바닥":"땅빠닥","방바닥":"방빠닥","손가락":"손까락","발가락":"발까락","등불":"등뿔","봄바람":"봄빠람","신바람":"신빠람","물결":"물껼","숨결":"숨껼","바람결":"바람껼","눈동자":"눈똥자","눈병":"눈뼝","눈빛":"눈삗","달빛":"달삗","별빛":"별삗","불빛":"불삗","봄비":"봄삐","밤비":"밤삐","문고리":"문꼬리","줄넘기":"줄넘끼","숨바꼭질":"숨바꼭찔","갈등":"갈뜽","갈증":"갈쯩","갈대":"갈때","결정":"결쩡","결단":"결딴","결산":"결싼","결석":"결썩","결승":"결씅","결심":"결씸","결제":"결쩨","결재":"결째","결전":"결쩐","결속":"결쏙","결집":"결찝","골수":"골쑤","골절":"골쩔","골자":"골짜","골동품":"골똥품","달성":"달썽","말단":"말딴","말살":"말쌀","말세":"말쎄","말소":"말쏘","몰두":"몰뚜","몰수":"몰쑤","몰살":"몰쌀","발달":"발딸","발전":"발쩐","발생":"발쌩","발사":"발싸","발상":"발쌍","발송":"발쏭","별도":"별또","별세":"별쎄","별장":"별짱","별종":"별쫑","불신":"불씬","불사":"불싸","살상":"살쌍","살생":"살쌩","설득":"설뜩","설정":"설쩡","설사":"설싸","실수":"실쑤","실제":"실쩨","실질":"실찔","실시":"실씨","실적":"실쩍","실전":"실쩐","실습":"실씁","실증":"실쯩","실속":"실쏙","실종":"실쫑","열정":"열쩡","열쇠":"열쒜","열대":"열때","열등":"열뜽","열도":"열또","열성":"열썽","월세":"월쎄","월등":"월뜽","일정":"일쩡","일시":"일씨","일생":"일쌩","일대":"일때","일등":"일뜽","일당":"일땅","일종":"일쫑","일주":"일쭈","일지":"일찌","일자":"일짜","일절":"일쩔","일식":"일씩","일심":"일씸","일신":"일씬","일수":"일쑤","절대":"절때","절단":"절딴","절도":"절또","절정":"절쩡","절제":"절쩨","절실":"절씰","질서":"질써","질주":"질쭈","철도":"철또","철저":"철쩌","철수":"철쑤","철사":"철싸","철제":"철쩨","출장":"출짱","출석":"출썩","출산":"출싼","출생":"출쌩","출동":"출똥","출전":"출쩐","칠십":"칠씹","팔십":"팔씹","팔도":"팔또","팔자":"팔짜","탈선":"탈썬","탈주":"탈쭈","탈세":"탈쎄","탈수":"탈쑤","필수":"필쑤","할당":"할땅","할증":"할쯩","혈당":"혈땅","활동":"활똥","색연필":"색년필","물약":"물략","알약":"알략","서울역":"서울력","부산역":"부산녁","대전역":"대전녁","강남역":"강남녁","용산역":"용산녁","수원역":"수원녁","시청역":"시청녁","인천역":"인천녁","신촌역":"신촌녁","한여름":"한녀름","늦여름":"늦녀름","식용유":"식용뉴","휘발유":"휘발류","윤활유":"윤활류","솜이불":"솜니불","홑이불":"홑니불","맨입":"맨닙","앞일":"앞닐","뒷일":"뒷닐","옛이야기":"옛니야기","막일":"막닐","헛일":"헛닐","큰일":"큰닐","별일":"별릴","할일":"할릴","볼일":"볼릴","집안일":"집안닐","들일":"들릴","밭일":"밭닐","논일":"논닐","부엌일":"부엌닐","밭이랑":"밭니랑","내복약":"내복냑","눈요기":"눈뇨기","불여우":"불려우","콩엿":"콩녇","물엿":"물렫","담요":"담뇨","핵융합":"핵늉합","영업용":"영업뇽","교육용":"교육뇽","가정용":"가정뇽","학생용":"학생뇽","성인용":"성인뇽","개인용":"개인뇽","국민연금":"국민년금","한국영화":"한국녕화","신여성":"신녀성","송별연":"송별련","발연기":"발련기","백육":"백뉵","천육":"천뉵","만육":"만뉵","팔육":"팔륙","맛있":"마싰","멋있":"머싰","맛없":"마덦","멋없":"머덦","끝없":"끄덦","값없":"가벖","넋없":"너겂","겉옷":"거돋","헛웃음":"허두슴","값어치":"가버치","꽃위":"꼬뒤","밭아래":"바다래","부엌안":"부어간","옷안":"오단","무릎아래":"무르바래","넓죽":"넙죽","넓적":"넙적","넓둥글":"넙둥글","생산량":"생산냥","결단력":"결딴녁","공권력":"공꿘녁","판단력":"판단녁","추진력":"추진녁","표현력":"표현녁","정신력":"정신녁","생존력":"생존녁","동원령":"동원녕","상견례":"상견녜","입원료":"입원뇨","운반료":"운반뇨","통신료":"통신뇨","이원론":"이원논","의견란":"의견난","임진란":"임진난","횡단로":"횡단노","구근류":"구근뉴","발전량":"발쩐냥","신문로":"신문노"},"noun_stems":{"대가":"대까","전과":"전꽈","창가":"창까","잠자리":"잠짜리"},"lexical_ui":["주의","회의","정의","동의","예의","거의","강의","협의","문의","논의","심의","건의","항의","이의","의의","성의","편의","취의","진의","고의","호의","선의","악의","도의","결의","제의","토의","모의","상의","하의","명의","대의","자의","타의","본의","실의","발의","전의","유의","무의"],"nasal_verb_stems":["신","안","감","남","담","삼","심","넘","숨","검","참","품","뿜","더듬","다듬","머금","보듬","껴안","끌어안","되감","휘감","갈아신","뛰어넘"],"lk_nouns":["닭","흙","칡","기슭","까닭","삵"],"bound_nouns_after_l":["것","거","걸","게","수","줄","데","바","듯","적","지","대로"]};

  const STEMS = makeMap(EXCEPTIONS_DATA.stems);
  const NOUN_STEMS = makeMap(EXCEPTIONS_DATA.noun_stems);
  const LEXICAL_UI = new Set(EXCEPTIONS_DATA.lexical_ui);
  const NASAL_VERB_STEMS = new Set(EXCEPTIONS_DATA.nasal_verb_stems);
  const LK_NOUNS = new Set(EXCEPTIONS_DATA.lk_nouns);
  const BOUND_NOUNS_AFTER_L = new Set(EXCEPTIONS_DATA.bound_nouns_after_l);

  function maxKeyLen(iter) {
    let m = 0;
    for (const k of iter) {
      if (k.length > m) m = k.length;
    }
    return m;
  }

  const MAX_STEM_LEN = maxKeyLen(Object.keys(EXCEPTIONS_DATA.stems));
  const MAX_NOUN_STEM_LEN = maxKeyLen(Object.keys(EXCEPTIONS_DATA.noun_stems));
  const MAX_NASAL_STEM_LEN = maxKeyLen(NASAL_VERB_STEMS);
  const MAX_BOUND_LEN = maxKeyLen(BOUND_NOUNS_AFTER_L);

  // -------------------------------------------------------------------------
  // Hangul syllable helpers
  // -------------------------------------------------------------------------

  function isHangulCode(cp) {
    return cp >= HANGUL_BASE && cp <= HANGUL_END;
  }

  function decomposeChar(ch) {
    const s = ch.charCodeAt(0) - HANGUL_BASE;
    const cho = (s / 588) | 0;
    const jung = ((s % 588) / 28) | 0;
    const jong = s % 28;
    return [CHOSEONG[cho], JUNGSEONG[jung], JONGSEONG[jong]];
  }

  function composeSyl(syl) {
    const code = HANGUL_BASE + CHO_IDX[syl[0]] * 588 + JUNG_IDX[syl[1]] * 28 + JONG_IDX[syl[2]];
    return String.fromCharCode(code);
  }

  function isParticleTail(tail) {
    if (!tail) return true;
    for (let i = 0; i < PARTICLE_TAILS.length; i++) {
      const p = PARTICLE_TAILS[i];
      if (tail === p || tail.startsWith(p)) return true;
    }
    return false;
  }

  function startsWithAny(s, prefixes) {
    for (let i = 0; i < prefixes.length; i++) {
      if (s.startsWith(prefixes[i])) return true;
    }
    return false;
  }

  function matchesBoundNounAfterL(word) {
    if (BOUND_NOUNS_AFTER_L.has(word)) return true;
    const upper = Math.min(word.length, MAX_BOUND_LEN);
    for (let ln = upper; ln >= 1; ln--) {
      const head = word.slice(0, ln);
      if (BOUND_NOUNS_AFTER_L.has(head)) {
        const tail = word.slice(ln);
        if (head === "듯" && (tail.startsWith("하") || tail.startsWith("해") || tail.startsWith("싶"))) {
          return true;
        }
        if (isParticleTail(tail)) return true;
      }
    }
    return false;
  }

  // -------------------------------------------------------------------------
  // Core phonological engine (Standard Seoul Korean, 표준발음법)
  // -------------------------------------------------------------------------

  function applyStage0Word(word) {
    const upper = Math.min(word.length, MAX_STEM_LEN);
    for (let ln = upper; ln >= 2; ln--) {
      const head = word.slice(0, ln);
      const repl = STEMS[head];
      if (repl !== undefined) return repl + word.slice(ln);
    }
    const upperN = Math.min(word.length, MAX_NOUN_STEM_LEN);
    for (let ln = upperN; ln >= 2; ln--) {
      const head = word.slice(0, ln);
      const repl = NOUN_STEMS[head];
      if (repl !== undefined && isParticleTail(word.slice(ln))) {
        return repl + word.slice(ln);
      }
    }
    return word;
  }

  function pronounceWordInternal(word, tensifyInitial) {
    let hangul = "";
    for (const ch of String(word)) {
      if (ch.length === 1 && isHangulCode(ch.charCodeAt(0))) {
        hangul += ch;
      }
    }
    if (!hangul) return "";

    const isLexicalUi = LEXICAL_UI.has(hangul) || hangul.endsWith("주의");
    const rewritten = applyStage0Word(hangul);
    const n = rewritten.length;
    const syls = new Array(n);
    for (let i = 0; i < n; i++) syls[i] = decomposeChar(rewritten[i]);

    // Optional cross-word Article 27 initial tensification (after -(으)ㄹ)
    if (tensifyInitial && TENSE[syls[0][0]] !== undefined) {
      syls[0][0] = TENSE[syls[0][0]];
    }

    // Stage 0b: Article 24 nasal verb stem + unambiguous verbal ending tensification
    const upperNv = Math.min(n - 1, MAX_NASAL_STEM_LEN);
    for (let ln = upperNv; ln >= 1; ln--) {
      const stem = rewritten.slice(0, ln);
      if (NASAL_VERB_STEMS.has(stem)) {
        const tail = rewritten.slice(ln);
        if (
          TENSE[syls[ln][0]] !== undefined &&
          (startsWithAny(tail, UNAMBIG_VERB_ENDINGS) ||
            (PURE_NASAL_VERB_STEMS.has(stem) && BARE_VERB_ENDINGS.has(tail)))
        ) {
          syls[ln][0] = TENSE[syls[ln][0]];
        }
        break;
      }
    }

    // Stage 0c: Article 27 intra-word -(으)ㄹ endings
    for (let i = 0; i < n - 1; i++) {
      if (syls[i][2] === "ㄹ" && TENSE[syls[i + 1][0]] !== undefined) {
        const tail = rewritten.slice(i + 1);
        if (L_TENSE_ENDINGS.has(tail) || (rewritten[i] === "을" && EUL_JI_ENDINGS.has(tail))) {
          syls[i + 1][0] = TENSE[syls[i + 1][0]];
        }
      }
    }

    // Step B: Word-final possessive particle 의 -> 에 (before liaison)
    if (
      n >= 2 &&
      syls[n - 1][0] === "ㅇ" &&
      syls[n - 1][1] === "ㅢ" &&
      syls[n - 1][2] === "" &&
      !isLexicalUi
    ) {
      syls[n - 1][1] = "ㅔ";
    }

    // Step C (Rule 1): ㅎ coalescence, deletion, ㅎ+ㅅ -> ㅆ, ㅎ+ㄴ -> ㄴㄴ (표준발음법 제12항)
    for (let i = 0; i < n - 1; i++) {
      const jong = syls[i][2];
      const ncho = syls[i + 1][0];
      const njung = syls[i + 1][1];
      const njong = syls[i + 1][2];

      if (jong === "ㅎ" || jong === "ㄶ" || jong === "ㅀ") {
        if (ncho === "ㅇ") {
          if (jong === "ㅎ") {
            syls[i][2] = "";
          } else if (jong === "ㄶ") {
            syls[i][2] = "";
            syls[i + 1][0] = "ㄴ";
          } else {
            syls[i][2] = "";
            syls[i + 1][0] = "ㄹ";
          }
        } else if (ASPIRATE[ncho] !== undefined) {
          syls[i + 1][0] = ASPIRATE[ncho];
          syls[i][2] = jong === "ㅎ" ? "" : jong === "ㄶ" ? "ㄴ" : "ㄹ";
        } else if (ncho === "ㅅ") {
          syls[i + 1][0] = "ㅆ";
          syls[i][2] = jong === "ㅎ" ? "" : jong === "ㄶ" ? "ㄴ" : "ㄹ";
        } else if (ncho === "ㄴ") {
          syls[i][2] = jong === "ㅀ" ? "ㄹ" : "ㄴ";
        }
      } else if (ncho === "ㅎ" && jong !== "") {
        if (
          (jong === "ㄷ" || jong === "ㅌ" || jong === "ㄾ") &&
          (njung === "ㅣ" || (njung === "ㅕ" && (njong === "" || njong === "ㅆ")))
        ) {
          syls[i + 1][0] = "ㅊ";
          syls[i][2] = jong === "ㄾ" ? "ㄹ" : "";
        } else if (jong === "ㄱ" || jong === "ㄲ" || jong === "ㅋ" || jong === "ㄳ") {
          syls[i][2] = "";
          syls[i + 1][0] = "ㅋ";
        } else if (jong === "ㄷ" || jong === "ㅅ" || jong === "ㅆ" || jong === "ㅊ" || jong === "ㅌ") {
          syls[i][2] = "";
          syls[i + 1][0] = "ㅌ";
        } else if (jong === "ㅂ" || jong === "ㅍ" || jong === "ㅄ") {
          syls[i][2] = "";
          syls[i + 1][0] = "ㅍ";
        } else if (jong === "ㅈ") {
          syls[i][2] = "";
          syls[i + 1][0] = "ㅊ";
        } else if (jong === "ㄵ") {
          syls[i][2] = "ㄴ";
          syls[i + 1][0] = "ㅊ";
        } else if (jong === "ㄺ") {
          syls[i][2] = "ㄹ";
          syls[i + 1][0] = "ㅋ";
        } else if (jong === "ㄼ" || jong === "ㄿ") {
          syls[i][2] = "ㄹ";
          syls[i + 1][0] = "ㅍ";
        } else if (jong === "ㄾ") {
          syls[i][2] = "ㄹ";
          syls[i + 1][0] = "ㅌ";
        }
      }
    }

    // Step D (Rule 2): Palatalization (구개음화, 표준발음법 제17항)
    for (let i = 0; i < n - 1; i++) {
      const jong = syls[i][2];
      const ncho = syls[i + 1][0];
      const njung = syls[i + 1][1];
      const njong = syls[i + 1][2];
      if (ncho === "ㅇ" && (njung === "ㅣ" || (njung === "ㅕ" && (njong === "" || njong === "ㅆ")))) {
        if (jong === "ㄷ") {
          syls[i][2] = "";
          syls[i + 1][0] = "ㅈ";
        } else if (jong === "ㅌ") {
          syls[i][2] = "";
          syls[i + 1][0] = "ㅊ";
        } else if (jong === "ㄾ") {
          syls[i][2] = "ㄹ";
          syls[i + 1][0] = "ㅊ";
        }
      }
    }

    // Step E (Rule 3): Regular ㄴ-insertion (표준발음법 제29항)
    for (let i = 0; i < n - 1; i++) {
      if (syls[i][2] !== "" && syls[i + 1][0] === "ㅇ") {
        const cur = syls[i];
        const nxt = syls[i + 1];
        if (nxt[1] === "ㅣ" && nxt[2] === "ㅍ") {
          nxt[0] = "ㄴ";
        } else if (
          cur[0] === "ㅅ" && cur[1] === "ㅣ" && cur[2] === "ㅂ" &&
          nxt[0] === "ㅇ" && nxt[1] === "ㅠ" && nxt[2] === "ㄱ"
        ) {
          nxt[0] = "ㄴ";
        } else if (
          nxt[0] === "ㅇ" && nxt[1] === "ㅕ" && nxt[2] === "ㄹ" &&
          i + 2 < n &&
          syls[i + 2][0] === "ㅊ" && syls[i + 2][1] === "ㅏ" && syls[i + 2][2] === ""
        ) {
          nxt[0] = "ㄴ";
        } else if (i + 2 < n) {
          const tail2 = composeSyl(syls[i + 1]) + composeSyl(syls[i + 2]);
          if (NATIVE_Y_UNITS.has(tail2)) {
            const prev1 = composeSyl(syls[i]);
            const prev2 = i >= 1 ? composeSyl(syls[i - 1]) + prev1 : "";
            if (NATIVE_TENS.has(prev1) || NATIVE_TENS.has(prev2)) {
              nxt[0] = "ㄴ";
            }
          }
        }
      }
    }

    // Step F (Rule 4): Liaison / resyllabification (연음, 표준발음법 제13-14항)
    for (let i = 0; i < n - 1; i++) {
      const jong = syls[i][2];
      if (jong !== "" && syls[i + 1][0] === "ㅇ") {
        const split = DOUBLE_CODA_LIAISON[jong];
        if (split !== undefined) {
          syls[i][2] = split[0];
          syls[i + 1][0] = split[1];
        } else if (jong !== "ㅇ" && jong !== "ㅎ") {
          syls[i + 1][0] = jong;
          syls[i][2] = "";
        }
      }
    }

    // Step G (Rule 5): Cluster simplification + ㄺ+ㄱ, 밟-, Art. 24/25
    for (let i = 0; i < n; i++) {
      const jong = syls[i][2];
      if (!jong) continue;
      const hasNext = i + 1 < n;
      const ncho = hasNext ? syls[i + 1][0] : "";

      if (jong === "ㄺ") {
        if (hasNext && ncho === "ㄱ" && !LK_NOUNS.has(composeSyl(syls[i]))) {
          syls[i][2] = "ㄹ";
          syls[i + 1][0] = "ㄲ";
        } else {
          syls[i][2] = "ㄱ";
        }
      } else if (jong === "ㄼ") {
        if (composeSyl(syls[i]) === "밟") {
          syls[i][2] = "ㅂ";
        } else {
          const isYeodeol = i >= 1 && composeSyl(syls[i - 1]) === "여" && composeSyl(syls[i]) === "덟";
          if (hasNext && (ncho === "ㄱ" || ncho === "ㄷ" || ncho === "ㅅ" || ncho === "ㅈ") && !isYeodeol) {
            syls[i + 1][0] = TENSE[ncho];
          }
          syls[i][2] = "ㄹ";
        }
      } else if (jong === "ㄾ") {
        if (hasNext && (ncho === "ㄱ" || ncho === "ㄷ" || ncho === "ㅅ" || ncho === "ㅈ")) {
          syls[i + 1][0] = TENSE[ncho];
        }
        syls[i][2] = "ㄹ";
      } else if (jong === "ㄵ") {
        if (hasNext && (ncho === "ㄱ" || ncho === "ㄷ" || ncho === "ㅅ" || ncho === "ㅈ")) {
          syls[i + 1][0] = TENSE[ncho];
        }
        syls[i][2] = "ㄴ";
      } else if (jong === "ㄻ") {
        let isSalmNoun = false;
        if (composeSyl(syls[i]) === "삶" && hasNext) {
          let rest = "";
          for (let j = i + 1; j < n; j++) rest += composeSyl(syls[j]);
          isSalmNoun = startsWithAny(rest, SALM_PARTICLE_PREFIXES);
        }
        const isPassiveGi =
          hasNext &&
          syls[i + 1][0] === "ㄱ" && syls[i + 1][1] === "ㅣ" && syls[i + 1][2] === "" &&
          i + 2 < n;
        if (
          hasNext &&
          (ncho === "ㄱ" || ncho === "ㄷ" || ncho === "ㅅ" || ncho === "ㅈ") &&
          !isSalmNoun &&
          !isPassiveGi
        ) {
          syls[i + 1][0] = TENSE[ncho];
        }
        syls[i][2] = "ㅁ";
      } else if (SIMPLE_CLUSTER_DROP[jong] !== undefined) {
        syls[i][2] = SIMPLE_CLUSTER_DROP[jong];
      }
    }

    // Step H (Rule 6): Coda neutralization (7-coda rule)
    for (let i = 0; i < n; i++) {
      const jong = syls[i][2];
      if (NEUTRALIZE_CODA[jong] !== undefined) {
        syls[i][2] = NEUTRALIZE_CODA[jong];
      }
    }

    // Step I (Rule 7): Post-obstruent tensification (표준발음법 제23항)
    for (let i = 0; i < n - 1; i++) {
      const jong = syls[i][2];
      const ncho = syls[i + 1][0];
      if ((jong === "ㄱ" || jong === "ㄷ" || jong === "ㅂ") && TENSE[ncho] !== undefined) {
        syls[i + 1][0] = TENSE[ncho];
      }
    }

    // Step J (Rule 8): Nasalization (표준발음법 제18-19항)
    for (let i = 0; i < n - 1; i++) {
      const jong = syls[i][2];
      const ncho = syls[i + 1][0];
      if (NASALIZE[jong] !== undefined && ncho === "ㄹ") {
        syls[i][2] = NASALIZE[jong];
        syls[i + 1][0] = "ㄴ";
      } else if ((jong === "ㅁ" || jong === "ㅇ") && ncho === "ㄹ") {
        syls[i + 1][0] = "ㄴ";
      } else if (NASALIZE[jong] !== undefined && (ncho === "ㄴ" || ncho === "ㅁ")) {
        syls[i][2] = NASALIZE[jong];
      }
    }

    // Step K (Rule 9): Lateralization (표준발음법 제20항)
    for (let i = 0; i < n - 1; i++) {
      const jong = syls[i][2];
      const ncho = syls[i + 1][0];
      if (jong === "ㄹ" && ncho === "ㄴ") {
        syls[i + 1][0] = "ㄹ";
      } else if (jong === "ㄴ" && ncho === "ㄹ") {
        syls[i][2] = "ㄹ";
      }
    }

    // Step L (Rule 10): Vowel & glide rules (표준발음법 제5항)
    for (let i = 0; i < n; i++) {
      const cho = syls[i][0];
      const jung = syls[i][1];
      if ((cho === "ㅈ" || cho === "ㅉ" || cho === "ㅊ") && jung === "ㅕ") {
        syls[i][1] = "ㅓ";
      } else if (cho !== "ㅇ" && cho !== "ㄹ" && jung === "ㅖ") {
        syls[i][1] = "ㅔ";
      } else if (jung === "ㅢ") {
        if (cho !== "ㅇ" || i > 0) {
          syls[i][1] = "ㅣ";
        }
      }
    }

    let out = "";
    for (let i = 0; i < n; i++) out += composeSyl(syls[i]);
    return out;
  }

  function pronounceWord(word) {
    return pronounceWordInternal(word, false);
  }

  function hangulToPhones(pronouncedHangul) {
    const out = [];
    for (const ch of String(pronouncedHangul)) {
      if (ch.length !== 1 || !isHangulCode(ch.charCodeAt(0))) continue;
      const syl = decomposeChar(ch);
      const onset = ONSET_IPA[syl[0]];
      if (onset) out.push(onset);
      const v = VOWEL_IPA[syl[1]];
      for (let i = 0; i < v.length; i++) out.push(v[i]);
      const jong = syl[2];
      if (jong) {
        const norm =
          NEUTRALIZE_CODA[jong] !== undefined
            ? NEUTRALIZE_CODA[jong]
            : SIMPLE_CLUSTER_DROP[jong] !== undefined
            ? SIMPLE_CLUSTER_DROP[jong]
            : jong;
        const coda = CODA_IPA[norm];
        if (coda !== undefined) out.push(coda);
      }
    }
    return out;
  }

  function lookupOverride(word, overrides) {
    if (!overrides || typeof overrides !== "object") return null;
    if (!Object.prototype.hasOwnProperty.call(overrides, word)) return null;
    const val = overrides[word];
    if (val === null || val === undefined) return null;
    if (typeof val === "string") {
      const parts = val.trim() ? val.trim().split(/\s+/) : [];
      return parts.filter((p) => PHONE_SET.has(p));
    }
    if (Array.isArray(val)) {
      return val.filter((p) => PHONE_SET.has(p));
    }
    return null;
  }

  function tokenizeSpoken(spoken) {
    const tokens = [];
    let buf = "";
    for (const ch of String(spoken)) {
      if (ch.length === 1 && isHangulCode(ch.charCodeAt(0))) {
        buf += ch;
      } else {
        if (buf.length > 0) {
          tokens.push(buf);
          buf = "";
        }
        if (PUNCTUATION.has(ch)) tokens.push(ch);
      }
    }
    if (buf.length > 0) tokens.push(buf);
    return tokens;
  }

  function wordToPhones(word, overrides) {
    const ov = lookupOverride(word, overrides || null);
    if (ov !== null) return ov;
    return hangulToPhones(pronounceWordInternal(word, false));
  }

  function pronounce(spoken) {
    const tokens = tokenizeSpoken(spoken);
    const out = [];
    let prevWord = "";
    for (let i = 0; i < tokens.length; i++) {
      const tok = tokens[i];
      if (PUNCTUATION.has(tok)) {
        if (out.length > 0) {
          out[out.length - 1] += tok;
        } else {
          out.push(tok);
        }
        prevWord = "";
        continue;
      }
      const tensify =
        prevWord.length > 0 &&
        decomposeChar(prevWord[prevWord.length - 1])[2] === "ㄹ" &&
        matchesBoundNounAfterL(tok);
      out.push(pronounceWordInternal(tok, tensify));
      prevWord = tok;
    }
    return out.join(" ");
  }

  function g2p(spoken, overrides) {
    const tokens = tokenizeSpoken(spoken);
    const out = [];
    const ovMap = overrides || null;
    let prevWord = "";
    for (let i = 0; i < tokens.length; i++) {
      const tok = tokens[i];
      if (PUNCTUATION.has(tok)) {
        out.push(tok);
        prevWord = "";
        continue;
      }
      const ov = lookupOverride(tok, ovMap);
      if (ov !== null) {
        if (ov.length > 0) out.push(ov);
        prevWord = tok;
        continue;
      }
      const tensify =
        prevWord.length > 0 &&
        decomposeChar(prevWord[prevWord.length - 1])[2] === "ㄹ" &&
        matchesBoundNounAfterL(tok);
      const phones = hangulToPhones(pronounceWordInternal(tok, tensify));
      if (phones.length > 0) out.push(phones);
      prevWord = tok;
    }
    return out;
  }

  const api = {
    SPECIALS,
    PUNCTUATION,
    CONSONANTS,
    VOWELS,
    GLIDES,
    RESERVED,
    SYMBOLS,
    PHONE_SET,
    EXCEPTIONS_DATA,
    g2p,
    wordToPhones,
    textToPhones: g2p,
    pronounce,
    pronounceWord,
    hangulToPhones,
    word_to_phones: wordToPhones,
    text_to_phones: g2p,
    pronounce_word: pronounceWord,
    hangul_to_phones: hangulToPhones,
  };

  if (typeof module !== "undefined" && module.exports) module.exports = api;
  root.TinyVocaKoG2P = api;
})(typeof self !== "undefined" ? self : globalThis);
