// Deterministic Standard Japanese readings for the book-reader front end.
// Mirror of src/tiny_voca_vi/frontends/ja/normalize.py. Works in a classic
// Web Worker, the browser window, and Node. No runtime dependencies.
(function (root) {
  "use strict";

  const MAX_INPUT = 100_000;
  const TABLES = {"letter_names":{"a":"エー","b":"ビー","c":"シー","d":"ディー","e":"イー","f":"エフ","g":"ジー","h":"エイチ","i":"アイ","j":"ジェイ","k":"ケー","l":"エル","m":"エム","n":"エヌ","o":"オー","p":"ピー","q":"キュー","r":"アール","s":"エス","t":"ティー","u":"ユー","v":"ブイ","w":"ダブリュー","x":"エックス","y":"ワイ","z":"ゼット"},"abbreviations":{"dr":"ドクター","mr":"ミスター","mrs":"ミセス","ms":"ミズ","prof":"プロフェッサー","vs":"バーサス","etc":"など","no":"ナンバー","vol":"ボリューム","fig":"ず","ch":"チャプター","pp":"ページ","p":"ページ","tel":"でんわ","fax":"ファックス"},"latin_lexicalized":{"nasa":"ナサ","jaxa":"ジャクサ","unesco":"ユネスコ","unicef":"ユニセフ","nato":"ナトー","asean":"アセアン","apec":"エイペック","opec":"オペック","fifa":"フィファ","covid":"コビッド","radar":"レーダー","laser":"レーザー","sonar":"ソナー","scuba":"スキューバ","wifi":"ワイファイ","wi-fi":"ワイファイ","bluetooth":"ブルートゥース","internet":"インターネット","email":"イーメール","e-mail":"イーメール","e-book":"イーブック","web":"ウェブ","app":"アプリ","blog":"ブログ","youtube":"ユーチューブ","google":"グーグル","apple":"アップル","amazon":"アマゾン","netflix":"ネットフリックス","meta":"メタ","tesla":"テスラ","openai":"オープンエーアイ","chatgpt":"チャットジーピーティー","twitter":"ツイッター","line":"ライン","zoom":"ズーム","sony":"ソニー","toyota":"トヨタ","honda":"ホンダ","nintendo":"ニンテンドー","python":"パイソン","java":"ジャバ","javascript":"ジャバスクリプト","linux":"リナックス","windows":"ウィンドウズ","android":"アンドロイド","iphone":"アイフォーン","ipad":"アイパッド","mac":"マック","tokyo":"トウキョウ","kyoto":"キョウト","osaka":"オオサカ","japan":"ジャパン","paris":"パリ","london":"ロンドン","coffee":"コーヒー","cafe":"カフェ","hotel":"ホテル","taxi":"タクシー","bus":"バス","news":"ニュース","radio":"ラジオ","piano":"ピアノ","violin":"バイオリン","guitar":"ギター","camera":"カメラ","computer":"コンピューター","smartphone":"スマートフォン","robot":"ロボット","data":"データ","system":"システム","project":"プロジェクト","team":"チーム","game":"ゲーム","music":"ミュージック","movie":"ムービー","book":"ブック","test":"テスト","check":"チェック","ok":"オーケー","okay":"オーケー","yes":"イエス","hello":"ハロー","love":"ラブ","star":"スター","super":"スーパー","smart":"スマート","global":"グローバル","digital":"デジタル","online":"オンライン","offline":"オフライン","service":"サービス","center":"センター","model":"モデル","design":"デザイン","brand":"ブランド","market":"マーケット","energy":"エネルギー","studio":"スタジオ","classic":"クラシック","jazz":"ジャズ","pop":"ポップ","rock":"ロック","drama":"ドラマ","comedy":"コメディー","fantasy":"ファンタジー","romance":"ロマンス","science":"サイエンス","fiction":"フィクション","art":"アート","sports":"スポーツ","golf":"ゴルフ","tennis":"テニス","soccer":"サッカー","marathon":"マラソン","olympic":"オリンピック","vitamin":"ビタミン","protein":"プロテイン","video":"ビデオ","audio":"オーディオ","media":"メディア","software":"ソフトウェア","hardware":"ハードウェア","network":"ネットワーク","server":"サーバー","cloud":"クラウド","code":"コード","file":"ファイル","link":"リンク","site":"サイト","page":"ページ","menu":"メニュー","card":"カード","point":"ポイント","bonus":"ボーナス","event":"イベント","sale":"セール","free":"フリー","open":"オープン","close":"クローズ","start":"スタート","stop":"ストップ","top":"トップ","best":"ベスト","first":"ファースト","new":"ニュー","big":"ビッグ","mini":"ミニ","pro":"プロ","max":"マックス","plus":"プラス","minus":"マイナス","zero":"ゼロ","j-pop":"ジェイポップ","k-pop":"ケーポップ","t-shirt":"ティーシャツ","vs":"バーサス"},"currencies":{"US$":["べいドル","セント"],"USD":["べいドル","セント"],"CA$":["カナダドル","セント"],"CAD":["カナダドル","セント"],"AU$":["オーストラリアドル","セント"],"AUD":["オーストラリアドル","セント"],"HK$":["ホンコンドル","セント"],"HKD":["ホンコンドル","セント"],"NT$":["たいわんドル",""],"TWD":["たいわんドル",""],"RMB":["げん",""],"CNY":["げん",""],"EUR":["ユーロ","セント"],"GBP":["ポンド","ペンス"],"JPY":["えん",""],"KRW":["ウォン",""],"$":["ドル","セント"],"€":["ユーロ","セント"],"£":["ポンド","ペンス"],"¥":["えん",""],"₩":["ウォン",""]},"speed_units":{"km/h":["じそく","キロメートル"],"km/s":["びょうそく","キロメートル"],"m/s":["びょうそく","メートル"],"m/min":["ふんそく","メートル"],"mph":["じそく","マイル"]},"units":{"°C":"どシー","°F":"どエフ","°":"ど","km²":"へいほうキロメートル","m²":"へいほうメートル","cm²":"へいほうセンチメートル","mm²":"へいほうミリメートル","m³":"りっぽうメートル","cm³":"りっぽうセンチメートル","mm³":"りっぽうミリメートル","km":"キロメートル","cm":"センチメートル","mm":"ミリメートル","μm":"マイクロメートル","nm":"ナノメートル","m":"メートル","mi":"マイル","yd":"ヤード","ft":"フィート","in":"インチ","ha":"ヘクタール","kg":"キログラム","mg":"ミリグラム","μg":"マイクログラム","g":"グラム","t":"トン","lbs":"ポンド","lb":"ポンド","oz":"オンス","kL":"キロリットル","kl":"キロリットル","mL":"ミリリットル","ml":"ミリリットル","dL":"デシリットル","dl":"デシリットル","L":"リットル","l":"リットル","cc":"シーシー","ms":"ミリびょう","sec":"びょう","s":"びょう","min":"ふん","hrs":"じかん","hr":"じかん","h":"じかん","TB":"テラバイト","GB":"ギガバイト","MB":"メガバイト","KB":"キロバイト","kB":"キロバイト","Gbps":"ギガビーピーエス","Mbps":"メガビーピーエス","kbps":"キロビーピーエス","bps":"ビーピーエス","GHz":"ギガヘルツ","MHz":"メガヘルツ","kHz":"キロヘルツ","Hz":"ヘルツ","kcal":"キロカロリー","cal":"カロリー","kWh":"キロワットじ","MW":"メガワット","kW":"キロワット","W":"ワット","kV":"キロボルト","V":"ボルト","mA":"ミリアンペア","Ω":"オーム","hPa":"ヘクトパスカル","Pa":"パスカル","dB":"デシベル","ppm":"ピーピーエム","rpm":"アールピーエム","fps":"エフピーエス","dpi":"ディーピーアイ","px":"ピクセル","mol":"モル","G":"ジー","p":"ページ","pp":"ページ"},"eras":{"令和":["れいわ",1,99],"平成":["へいせい",1,31],"昭和":["しょうわ",1,64],"大正":["たいしょう",1,15],"明治":["めいじ",1,45]},"counters":{"人前":["にんまえ","N4"],"人分":["にんぶん","N4"],"人組":["にんぐみ","NIN"],"人目":["にんめ","NIN"],"人":["にん","NIN"],"日間":["にちかん","DAY_DUR"],"日目":["にちめ","DAY_DUR"],"日":["にち","DAY_DUR"],"時間目":["じかんめ","JIKAN"],"時間":["じかん","JIKAN"],"時半":["じはん","JI"],"時":["じ","JI"],"分間":["ふんかん","H_P4"],"分":["ふん","H_P4"],"秒間":["びょうかん","PLAIN"],"秒":["びょう","PLAIN"],"年間":["ねんかん","N4"],"年目":["ねんめ","N4"],"年生":["ねんせい","N4"],"年代":["ねんだい","N4"],"年":["ねん","N4"],"ヶ月間":["かげつかん","K_GEM"],"か月間":["かげつかん","K_GEM"],"カ月間":["かげつかん","K_GEM"],"ケ月間":["かげつかん","K_GEM"],"ヵ月間":["かげつかん","K_GEM"],"箇月間":["かげつかん","K_GEM"],"ヶ月":["かげつ","K_GEM"],"か月":["かげつ","K_GEM"],"カ月":["かげつ","K_GEM"],"ケ月":["かげつ","K_GEM"],"ヵ月":["かげつ","K_GEM"],"箇月":["かげつ","K_GEM"],"カ国":["かこく","K_GEM"],"ヶ国":["かこく","K_GEM"],"か国":["かこく","K_GEM"],"箇国":["かこく","K_GEM"],"箇所":["かしょ","K_GEM"],"ヵ所":["かしょ","K_GEM"],"ヶ所":["かしょ","K_GEM"],"か所":["かしょ","K_GEM"],"週間":["しゅうかん","S_GEM"],"周年":["しゅうねん","S_GEM"],"週":["しゅう","S_GEM"],"世紀":["せいき","S_GEM"],"本目":["ほんめ","H_B"],"本":["ほん","H_B"],"匹目":["ひきめ","H_B"],"匹":["ひき","H_B"],"杯目":["はいめ","H_B"],"杯":["はい","H_B"],"遍":["へん","H_B"],"篇":["へん","H_B"],"編":["へん","H_B"],"俵":["ひょう","H_B"],"泊":["はく","H_P"],"拍":["はく","H_P"],"票":["ひょう","H_P"],"発":["はつ","H_P"],"品":["ひん","H_P"],"歩":["ほ","H_P"],"版":["はん","H_P"],"箱":["はこ","HAKO"],"袋":["ふくろ","WAGO2"],"階建て":["かいだて","K_G"],"階":["かい","K_G"],"軒":["けん","K_G"],"回目":["かいめ","K_GEM"],"回":["かい","K_GEM"],"個目":["こめ","K_GEM"],"個":["こ","K_GEM"],"箇":["こ","K_GEM"],"件":["けん","K_GEM"],"巻":["かん","K_GEM"],"曲":["きょく","K_GEM"],"脚":["きゃく","K_GEM"],"機":["き","K_GEM"],"基":["き","K_GEM"],"期":["き","K_GEM"],"区":["く","K_GEM"],"句":["く","K_GEM"],"課":["か","K_GEM"],"科":["か","K_GEM"],"国":["こく","K_GEM"],"校":["こう","K_GEM"],"項":["こう","K_GEM"],"館":["かん","K_GEM"],"艦":["かん","K_GEM"],"局":["きょく","K_GEM"],"級":["きゅう","K_GEM"],"球":["きゅう","K_GEM"],"組":["くみ","WAGO2"],"歳":["さい","SAI"],"才":["さい","S_GEM"],"冊目":["さつめ","S_GEM"],"冊":["さつ","S_GEM"],"席":["せき","S_GEM"],"隻":["せき","S_GEM"],"足":["そく","S_Z"],"章":["しょう","S_GEM"],"節":["せつ","S_GEM"],"世":["せい","S_GEM"],"戦":["せん","S_GEM"],"勝":["しょう","S_GEM"],"種":["しゅ","S_GEM"],"首":["しゅ","S_GEM"],"食":["しょく","S_GEM"],"色":["しょく","S_GEM"],"尺":["しゃく","S_GEM"],"寸":["すん","S_GEM"],"升":["しょう","S_GEM"],"層":["そう","S_GEM"],"艘":["そう","S_GEM"],"社":["しゃ","S_GEM"],"点":["てん","T_GEM"],"着":["ちゃく","T_GEM"],"通":["つう","T_GEM"],"頭":["とう","T_GEM"],"棟":["とう","T_GEM"],"等":["とう","T_GEM"],"丁目":["ちょうめ","T_GEM"],"丁":["ちょう","T_GEM"],"挺":["ちょう","T_GEM"],"対":["つい","T_GEM"],"体":["たい","T_GEM"],"艇":["てい","T_GEM"],"滴":["てき","T_GEM"],"坪":["つぼ","T_GEM"],"粒":["つぶ","WAGO2"],"皿":["さら","WAGO2"],"晩":["ばん","WAGO2"],"つ":["つ","TSU"],"羽":["わ","WA"],"円":["えん","YEN"],"位":["い","PLAIN"],"枚目":["まいめ","PLAIN"],"枚":["まい","PLAIN"],"名":["めい","PLAIN"],"台":["だい","PLAIN"],"代目":["だいめ","PLAIN"],"代":["だい","PLAIN"],"度目":["どめ","PLAIN"],"度":["ど","PLAIN"],"番目":["ばんめ","PLAIN"],"番地":["ばんち","PLAIN"],"番線":["ばんせん","PLAIN"],"番":["ばん","PLAIN"],"号室":["ごうしつ","PLAIN"],"号車":["ごうしゃ","PLAIN"],"号線":["ごうせん","PLAIN"],"号":["ごう","PLAIN"],"倍":["ばい","PLAIN"],"割":["わり","PLAIN"],"部":["ぶ","PLAIN"],"段":["だん","PLAIN"],"弾":["だん","PLAIN"],"列":["れつ","PLAIN"],"両":["りょう","PLAIN"],"輪":["りん","PLAIN"],"語":["ご","PLAIN"],"字":["じ","PLAIN"],"行":["ぎょう","PLAIN"],"頁":["ページ","PLAIN"],"話":["わ","PLAIN"],"尾":["び","PLAIN"],"膳":["ぜん","PLAIN"],"夜":["や","PLAIN"],"畳":["じょう","PLAIN"],"条":["じょう","PLAIN"],"幕":["まく","PLAIN"],"場":["ば","PLAIN"],"次":["じ","PLAIN"],"敗":["はい","H_P"],"ページ目":["ページめ","PLAIN"],"ページ":["ページ","PLAIN"],"パーセント":["パーセント","PLAIN"],"ポイント":["ポイント","PLAIN"],"キロ":["キロ","PLAIN"],"メートル":["メートル","PLAIN"],"センチ":["センチ","PLAIN"],"ミリ":["ミリ","PLAIN"],"グラム":["グラム","PLAIN"],"リットル":["リットル","PLAIN"],"ドル":["ドル","PLAIN"],"セント":["セント","PLAIN"],"ユーロ":["ユーロ","PLAIN"],"ポンド":["ポンド","PLAIN"],"ウォン":["ウォン","PLAIN"]},"regnal_names":["ルイ","ヘンリー","エリザベス","チャールズ","エドワード","ジョージ","フィリップ","ヨハネ","パウロ","ベネディクト","フランシスコ","ピウス","レオ","クレメンス","インノケンティウス","アレクサンドル","ピョートル","ニコライ","イヴァン","カール","フリードリヒ","ヴィルヘルム","ナポレオン","フェリペ","アルフォンソ","フランツ","ハインリヒ","オットー","グスタフ","クリスチャン","フレデリク","教皇","皇帝","国王","女王","法王"],"roman_prefixes":["パート","チャプター","ボリューム","シーズン","エピソード","シリーズ","レベル","タイプ","クラス","マーク","フェーズ","ステージ","バージョン","ランク","グレード","モデル","世界大戦","大戦"],"ratio_context":["比率","割合","スコア","得点","勝敗","対戦","縮尺","画面","アスペクト比","縦横比","男女比","倍率","オッズ","確率","比"],"id_context":["電話番号","暗証番号","郵便番号","会員番号","管理番号","整理番号","出席番号","受付番号","口座番号","注文番号","問い合わせ番号","追跡番号","番号","パスワード","コード","型番","品番","内線","電話","携帯","連絡先"],"amp_context":["電流","定格","出力","電源","回路","ヒューズ","充電","電圧","電力"]};

  function toNullMap(obj) {
    const map = Object.create(null);
    for (const [k, v] of Object.entries(obj)) map[k] = v;
    return map;
  }

  function sortKeys(arr) {
    return Array.from(arr).sort((a, b) => (b.length - a.length) || (a < b ? -1 : a > b ? 1 : 0));
  }

  function escapeRegExp(str) {
    return str.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  }

  const LETTER_NAMES = toNullMap(TABLES.letter_names);
  const ABBREVIATIONS = toNullMap(TABLES.abbreviations);
  const LATIN_LEX = toNullMap(TABLES.latin_lexicalized);
  const CURRENCIES = toNullMap(TABLES.currencies);
  const SPEED_UNITS = toNullMap(TABLES.speed_units);
  const UNITS = toNullMap(TABLES.units);
  const ERAS = toNullMap(TABLES.eras);
  const COUNTERS = toNullMap(TABLES.counters);
  const REGNAL_NAMES = sortKeys(TABLES.regnal_names);
  const ROMAN_PREFIXES = sortKeys(TABLES.roman_prefixes);
  const RATIO_CONTEXT = TABLES.ratio_context;
  const ID_CONTEXT = sortKeys(TABLES.id_context);
  const AMP_CONTEXT = TABLES.amp_context;

  const DIGITS_DEC = ["れい", "いち", "に", "さん", "よん", "ご", "ろく", "なな", "はち", "きゅう"];
  const DIGITS_ID = ["ゼロ", "いち", "に", "さん", "よん", "ご", "ろく", "なな", "はち", "きゅう"];
  const HUNDREDS = [
    "", "ひゃく", "にひゃく", "さんびゃく", "よんひゃく", "ごひゃく",
    "ろっぴゃく", "ななひゃく", "はっぴゃく", "きゅうひゃく",
  ];
  const THOUSANDS = [
    "", "せん", "にせん", "さんぜん", "よんせん", "ごせん",
    "ろくせん", "ななせん", "はっせん", "きゅうせん",
  ];
  const SCALES = ["", "まん", "おく", "ちょう", "けい"];
  const SCALE_KANJI = toNullMap({ "万": "まん", "億": "おく", "兆": "ちょう", "京": "けい" });
  const MONTHS = [
    "", "いちがつ", "にがつ", "さんがつ", "しがつ", "ごがつ", "ろくがつ",
    "しちがつ", "はちがつ", "くがつ", "じゅうがつ", "じゅういちがつ", "じゅうにがつ",
  ];
  const DAYS_SPECIAL = toNullMap({
    2: "ふつか", 3: "みっか", 4: "よっか", 5: "いつか", 6: "むいか",
    7: "なのか", 8: "ようか", 9: "ここのか", 10: "とおか",
    14: "じゅうよっか", 20: "はつか", 24: "にじゅうよっか",
  });
  const TSU_READINGS = [
    "", "ひとつ", "ふたつ", "みっつ", "よっつ", "いつつ",
    "むっつ", "ななつ", "やっつ", "ここのつ", "とお",
  ];
  const B_MAP = toNullMap({ "は": "ば", "ひ": "び", "ふ": "ぶ", "へ": "べ", "ほ": "ぼ" });
  const P_MAP = toNullMap({ "は": "ぱ", "ひ": "ぴ", "ふ": "ぷ", "へ": "ぺ", "ほ": "ぽ" });
  const G_MAP = toNullMap({ "か": "が", "き": "ぎ", "く": "ぐ", "け": "げ", "こ": "ご" });
  const Z_MAP = toNullMap({ "さ": "ざ", "し": "じ", "す": "ず", "せ": "ぜ", "そ": "ぞ" });

  const HW_KANA_BASE = toNullMap({
    "｡": "。", "｢": "「", "｣": "」", "､": "、", "･": "・",
    "ｦ": "ヲ", "ｧ": "ァ", "ｨ": "ィ", "ｩ": "ゥ", "ｪ": "ェ", "ｫ": "ォ",
    "ｬ": "ャ", "ｭ": "ュ", "ｮ": "ョ", "ｯ": "ッ", "ｰ": "ー",
    "ｱ": "ア", "ｲ": "イ", "ｳ": "ウ", "ｴ": "エ", "ｵ": "オ",
    "ｶ": "カ", "ｷ": "キ", "ｸ": "ク", "ｹ": "ケ", "ｺ": "コ",
    "ｻ": "サ", "ｼ": "シ", "ｽ": "ス", "ｾ": "セ", "ｿ": "ソ",
    "ﾀ": "タ", "ﾁ": "チ", "ﾂ": "ツ", "ﾃ": "テ", "ﾄ": "ト",
    "ﾅ": "ナ", "ﾆ": "ニ", "ﾇ": "ヌ", "ﾈ": "ネ", "ﾉ": "ノ",
    "ﾊ": "ハ", "ﾋ": "ヒ", "ﾌ": "フ", "ﾍ": "ヘ", "ﾎ": "ホ",
    "ﾏ": "マ", "ﾐ": "ミ", "ﾑ": "ム", "ﾒ": "メ", "ﾓ": "モ",
    "ﾔ": "ヤ", "ﾕ": "ユ", "ﾖ": "ヨ",
    "ﾗ": "ラ", "ﾘ": "リ", "ﾙ": "ル", "ﾚ": "レ", "ﾛ": "ロ",
    "ﾜ": "ワ", "ﾝ": "ン",
  });
  const HW_DAKUTEN = toNullMap({
    "ｳ": "ヴ",
    "ｶ": "ガ", "ｷ": "ギ", "ｸ": "グ", "ｹ": "ゲ", "ｺ": "ゴ",
    "ｻ": "ザ", "ｼ": "ジ", "ｽ": "ズ", "ｾ": "ゼ", "ｿ": "ゾ",
    "ﾀ": "ダ", "ﾁ": "ヂ", "ﾂ": "ヅ", "ﾃ": "デ", "ﾄ": "ド",
    "ﾊ": "バ", "ﾋ": "ビ", "ﾌ": "ブ", "ﾍ": "ベ", "ﾎ": "ボ",
  });
  const HW_HANDAKUTEN = toNullMap({
    "ﾊ": "パ", "ﾋ": "ピ", "ﾌ": "プ", "ﾍ": "ペ", "ﾎ": "ポ",
  });
  const DAKUTEN_MAP = toNullMap({
    "う": "ゔ", "か": "が", "き": "ぎ", "く": "ぐ", "け": "げ", "こ": "ご",
    "さ": "ざ", "し": "じ", "す": "ず", "せ": "ぜ", "そ": "ぞ",
    "た": "だ", "ち": "ぢ", "つ": "づ", "て": "で", "と": "ど",
    "は": "ば", "ひ": "び", "ふ": "ぶ", "へ": "べ", "ほ": "ぼ",
    "ウ": "ヴ", "カ": "ガ", "キ": "ギ", "ク": "グ", "ケ": "ゲ", "コ": "ゴ",
    "サ": "ザ", "シ": "ジ", "ス": "ズ", "セ": "ゼ", "ソ": "ゾ",
    "タ": "ダ", "チ": "ヂ", "ツ": "ヅ", "テ": "デ", "ト": "ド",
    "ハ": "バ", "ヒ": "ビ", "フ": "ブ", "ヘ": "ベ", "ホ": "ボ",
  });
  const HANDAKUTEN_MAP = toNullMap({
    "は": "ぱ", "ひ": "ぴ", "ふ": "ぷ", "へ": "ぺ", "ほ": "ぽ",
    "ハ": "パ", "ヒ": "ピ", "フ": "プ", "ヘ": "ペ", "ホ": "ポ",
  });

  const FOLD_LATIN = {
    a: "àáâãäåāăą", c: "çćĉċč", d: "ďđ", e: "èéêëēĕėęě", g: "ĝğġģ",
    h: "ĥħ", i: "ìíîïĩīĭį", j: "ĵ", k: "ķ", l: "ĺļľŀł", n: "ñńņň",
    o: "òóôõöøōŏő", r: "ŕŗř", s: "śŝşš", t: "ţťŧ", u: "ùúûüũūŭůűų",
    w: "ŵ", y: "ýÿŷ", z: "źżž",
  };
  const VULGAR = {
    "½": " 1/2", "⅓": " 1/3", "⅔": " 2/3", "¼": " 1/4", "¾": " 3/4",
    "⅕": " 1/5", "⅖": " 2/5", "⅗": " 3/5", "⅘": " 4/5", "⅙": " 1/6",
    "⅚": " 5/6", "⅛": " 1/8", "⅜": " 3/8", "⅝": " 5/8", "⅞": " 7/8",
  };
  const UNIT_LIGATURES = {
    "℃": "°C", "℉": "°F", "㎢": "km²", "㎡": "m²", "㎠": "cm²", "㎟": "mm²",
    "㎥": "m³", "㎤": "cm³", "㎜": "mm", "㎝": "cm", "㎞": "km", "㎏": "kg",
    "㎎": "mg", "㎖": "mL", "ℓ": "L", "㎐": "Hz", "㎑": "kHz", "㎒": "MHz",
    "㎓": "GHz", "㎘": "kL", "㎍": "μg", "㎛": "μm", "㎚": "nm", "㎳": "ms",
    "㎉": "kcal", "㏈": "dB", "㍱": "hPa", "㏊": "ha",
  };
  const UNICODE_ROMAN = toNullMap({
    "Ⅰ": "I", "Ⅱ": "II", "Ⅲ": "III", "Ⅳ": "IV", "Ⅴ": "V", "Ⅵ": "VI",
    "Ⅶ": "VII", "Ⅷ": "VIII", "Ⅸ": "IX", "Ⅹ": "X", "Ⅺ": "XI", "Ⅻ": "XII",
    "Ⅼ": "L", "Ⅽ": "C", "Ⅾ": "D", "Ⅿ": "M",
    "ⅰ": "I", "ⅱ": "II", "ⅲ": "III", "ⅳ": "IV", "ⅴ": "V", "ⅵ": "VI",
    "ⅶ": "VII", "ⅷ": "VIII", "ⅸ": "IX", "ⅹ": "X", "ⅺ": "XI", "ⅻ": "XII",
    "ⅼ": "L", "ⅽ": "C", "ⅾ": "D", "ⅿ": "M",
  });
  const CIRCLED = Object.create(null);
  for (let i = 0; i < 20; i++) CIRCLED[String.fromCharCode(0x2460 + i)] = String(i + 1);
  const DAIJI_MAP = toNullMap({
    "壱": "1", "壹": "1", "弐": "2", "貳": "2", "参": "3", "參": "3",
    "肆": "4", "伍": "5", "陸": "6", "漆": "7", "捌": "8", "玖": "9",
    "拾": "十", "佰": "百", "阡": "千", "仟": "千", "萬": "万", "〇": "0",
    "一": "1", "二": "2", "三": "3", "四": "4", "五": "5",
    "六": "6", "七": "7", "八": "8", "九": "9", "零": "0",
  });
  const INLINE_SPACES = " \t\v\f\x85\xa0\u1680\u2000\u2001\u2002\u2003\u2004" +
    "\u2005\u2006\u2007\u2008\u2009\u200a\u202f\u205f\u3000\ufeff";
  const LINE_BREAKS = "\n\r\u2028\u2029";

  const CHAR_MAP = Object.create(null);
  for (const [plain, chars] of Object.entries(FOLD_LATIN)) {
    for (const ch of chars) {
      CHAR_MAP[ch] = plain;
      CHAR_MAP[ch.toUpperCase()] = plain.toUpperCase();
    }
  }
  Object.assign(CHAR_MAP, {
    "ß": "ss", "æ": "ae", "Æ": "AE", "œ": "oe", "Œ": "OE", "ð": "d", "Ð": "D", "þ": "th", "Þ": "Th",
    "，": ",", "．": ".", "；": ";", "：": ":",
    "％": "%", "＋": "+", "－": "-", "−": "-", "﹣": "-", "‐": "-", "‑": "-",
    "～": "〜", "~": "〜",
    "／": "/", "⁄": "/",
    "（": "(", "）": ")", "［": "[", "］": "]", "｛": "{", "｝": "}",
    "＄": "$", "￥": "¥", "￡": "£", "￦": "₩",
    "＆": "&", "＠": "@", "＃": "#", "＝": "=",
    "？": "？", "！": "！",
  }, UNIT_LIGATURES, VULGAR);
  for (const ch of INLINE_SPACES) CHAR_MAP[ch] = " ";
  for (const ch of LINE_BREAKS) CHAR_MAP[ch] = "\n";
  for (let i = 0; i < 10; i++) CHAR_MAP[String.fromCharCode(0xFF10 + i)] = String(i);
  for (let i = 0; i < 26; i++) {
    CHAR_MAP[String.fromCharCode(0xFF21 + i)] = String.fromCharCode(65 + i);
    CHAR_MAP[String.fromCharCode(0xFF41 + i)] = String.fromCharCode(97 + i);
  }

  function asciiLower(text) {
    let out = "";
    for (let i = 0; i < text.length; i++) {
      const code = text.charCodeAt(i);
      out += (code >= 65 && code <= 90) ? String.fromCharCode(code + 32) : text[i];
    }
    return out;
  }

  function preprocessChars(text) {
    const raw = [];
    for (const ch of text) {
      if (raw.length === MAX_INPUT) break;
      raw.push(ch);
    }
    const out = [];
    const n = raw.length;
    let i = 0;
    while (i < n) {
      const ch = raw[i];
      const code = ch.codePointAt(0);
      if (code > 0xFFFF || (code >= 0xD800 && code <= 0xDFFF)) {
        i += 1;
        continue;
      }
      if (ch >= "\uff61" && ch <= "\uff9f") {
        const nxt = i + 1 < n ? raw[i + 1] : "";
        if (nxt === "ﾞ" && HW_DAKUTEN[ch]) {
          out.push(HW_DAKUTEN[ch]);
          i += 2;
          continue;
        }
        if (nxt === "ﾟ" && HW_HANDAKUTEN[ch]) {
          out.push(HW_HANDAKUTEN[ch]);
          i += 2;
          continue;
        }
        if (HW_KANA_BASE[ch]) out.push(HW_KANA_BASE[ch]);
        i += 1;
        continue;
      }
      if (ch === "\u3099") {
        if (out.length && DAKUTEN_MAP[out[out.length - 1]]) {
          out[out.length - 1] = DAKUTEN_MAP[out[out.length - 1]];
        }
        i += 1;
        continue;
      }
      if (ch === "\u309a") {
        if (out.length && HANDAKUTEN_MAP[out[out.length - 1]]) {
          out[out.length - 1] = HANDAKUTEN_MAP[out[out.length - 1]];
        }
        i += 1;
        continue;
      }
      if (ch === "ゝ" || ch === "ヽ") {
        if (out.length) {
          const prev = out[out.length - 1];
          if ((prev >= "\u3041" && prev <= "\u3096") || (prev >= "\u30a1" && prev <= "\u30f6")) {
            out.push(prev);
          }
        }
        i += 1;
        continue;
      }
      if (ch === "ゞ" || ch === "ヾ") {
        if (out.length) {
          const prev = out[out.length - 1];
          if (DAKUTEN_MAP[prev]) {
            out.push(DAKUTEN_MAP[prev]);
          } else if ((prev >= "\u3041" && prev <= "\u3096") || (prev >= "\u30a1" && prev <= "\u30f6")) {
            out.push(prev);
          }
        }
        i += 1;
        continue;
      }
      out.push(ch);
      i += 1;
    }
    return out.join("");
  }

  function foldWidth(text) {
    let out = "";
    for (let i = 0; i < text.length; i++) {
      const ch = text[i];
      out += CHAR_MAP[ch] !== undefined ? CHAR_MAP[ch] : ch;
    }
    return out;
  }

  function isAlnumAscii(ch) {
    if (!ch) return false;
    const c = ch.charCodeAt(0);
    return (c >= 48 && c <= 57) || (c >= 65 && c <= 90) || (c >= 97 && c <= 122);
  }

  function stripHyphenSign(text, start, num) {
    if (num.startsWith("-") && start > 0 && isAlnumAscii(text[start - 1])) {
      return num.slice(1);
    }
    return num;
  }

  function readIdDigits(raw) {
    let out = "";
    for (let i = 0; i < raw.length; i++) {
      const c = raw.charCodeAt(i);
      if (c >= 48 && c <= 57) out += DIGITS_ID[c - 48];
    }
    return out;
  }

  function readDecDigits(raw) {
    let out = "";
    for (let i = 0; i < raw.length; i++) {
      const c = raw.charCodeAt(i);
      if (c >= 48 && c <= 57) out += DIGITS_DEC[c - 48];
    }
    return out;
  }

  function underMyriad(val, isScaleHead = false) {
    const parts = [];
    const th = Math.floor(val / 1000);
    const hu = Math.floor(val / 100) % 10;
    const te = Math.floor(val / 10) % 10;
    const on = val % 10;
    if (th) {
      if (th === 1 && isScaleHead && hu === 0 && te === 0 && on === 0) {
        parts.push("いっせん");
      } else {
        parts.push(THOUSANDS[th]);
      }
    }
    if (hu) parts.push(HUNDREDS[hu]);
    if (te) parts.push(te === 1 ? "じゅう" : DIGITS_DEC[te] + "じゅう");
    if (on) parts.push(DIGITS_DEC[on]);
    return parts.join("");
  }

  function attachScale(groupVal, scale) {
    if (!scale) return underMyriad(groupVal, false);
    const head = underMyriad(groupVal, true);
    if (scale === "ちょう") {
      if (groupVal % 10 === 1 && head.endsWith("いち")) return head.slice(0, -1) + "っちょう";
      if (groupVal % 10 === 8 && head.endsWith("はち")) return head.slice(0, -1) + "っちょう";
      if (groupVal % 10 === 0 && Math.floor(groupVal / 10) % 10 !== 0 && head.endsWith("じゅう")) {
        return head.slice(0, -2) + "ゅっちょう";
      }
    } else if (scale === "けい") {
      if (groupVal % 10 === 1 && head.endsWith("いち")) return head.slice(0, -1) + "っけい";
      if (groupVal % 10 === 6 && head.endsWith("ろく")) return head.slice(0, -1) + "っけい";
      if (groupVal % 10 === 8 && head.endsWith("はち")) return head.slice(0, -1) + "っけい";
      if (groupVal % 10 === 0 && Math.floor(groupVal / 10) % 10 !== 0 && head.endsWith("じゅう")) {
        return head.slice(0, -2) + "ゅっけい";
      }
      if (groupVal % 100 === 0 && Math.floor(groupVal / 100) % 10 !== 0 && head.endsWith("く")) {
        return head.slice(0, -1) + "っけい";
      }
    }
    return head + scale;
  }

  function stripLeadingZeros(raw) {
    let i = 0;
    while (i < raw.length && raw[i] === "0") i++;
    return raw.slice(i);
  }

  function cardinal(raw) {
    const s = stripLeadingZeros(raw);
    if (!s) return "ゼロ";
    if (s.length > 4 * SCALES.length) return readIdDigits(s);
    const groups = [];
    let n = s.length;
    let idx = 0;
    while (n > 0) {
      const start = Math.max(0, n - 4);
      const g = Number(s.slice(start, n));
      if (g) groups.push(attachScale(g, SCALES[idx]));
      n = start;
      idx += 1;
    }
    return groups.reverse().join("") || "ゼロ";
  }

  function applyTenGem(wholeRaw) {
    const s = stripLeadingZeros(wholeRaw);
    if (!s) return "れい";
    return readCounterInt(s, "てん", "T_GEM").slice(0, -2);
  }

  function decimal(raw, zeroWord = "ゼロ") {
    let sign = "";
    if (raw.startsWith("+")) {
      sign = "プラス";
      raw = raw.slice(1);
    } else if (raw.startsWith("-")) {
      sign = "マイナス";
      raw = raw.slice(1);
    }
    const dot = raw.indexOf(".");
    if (dot !== -1) {
      const whole = raw.slice(0, dot);
      const frac = raw.slice(dot + 1);
      return sign + applyTenGem(whole || "0") + "てん" + readDecDigits(frac);
    }
    const s = stripLeadingZeros(raw);
    if (!s) return sign + zeroWord;
    return sign + cardinal(s);
  }

  function firstReplace(reading, mapping) {
    const first = reading[0];
    return (mapping[first] !== undefined ? mapping[first] : first) + reading.slice(1);
  }

  function readCounterInt(raw, reading, cls) {
    const s = stripLeadingZeros(raw);
    if (!s) {
      if (cls === "JI" || reading === "ど" || reading === "どシー" || reading === "どエフ") {
        return "れい" + reading;
      }
      return "ゼロ" + reading;
    }
    if (s.length > 4 * SCALES.length) return readIdDigits(s) + reading;

    const smallVal = s.length <= 4 ? Number(s) : -1;

    if (cls === "TSU") {
      if (smallVal >= 1 && smallVal <= 10) return TSU_READINGS[smallVal];
      return cardinal(s) + "つ";
    }

    if (cls === "DAY_CAL" || cls === "DAY_DUR") {
      const suffix = reading.startsWith("にち") ? reading.slice(2) : "";
      if (smallVal === 1) {
        if (cls === "DAY_CAL") return "ついたち" + suffix;
        return "いち" + reading;
      }
      if (DAYS_SPECIAL[smallVal] !== undefined) return DAYS_SPECIAL[smallVal] + suffix;
      if (cls === "DAY_CAL" && (smallVal === 19 || smallVal === 29)) {
        return (smallVal === 19 ? "じゅうくにち" : "にじゅうくにち") + suffix;
      }
      return cardinal(s) + reading;
    }

    if (cls === "NIN") {
      const suffix = reading.startsWith("にん") ? reading.slice(2) : "";
      if (smallVal === 1) return "ひとり" + suffix;
      if (smallVal === 2) return "ふたり" + suffix;
      cls = "N4";
    }

    if (cls === "SAI") {
      if (smallVal === 20) return "はたち";
      cls = "S_GEM";
    }

    if (cls === "WAGO2") {
      if (smallVal === 1) return "ひと" + reading;
      if (smallVal === 2) return "ふた" + reading;
      return cardinal(s) + reading;
    }

    if (cls === "HAKO") {
      if (smallVal === 1) return "ひとはこ";
      if (smallVal === 2) return "ふたはこ";
      cls = "H_B";
    }

    if (cls === "WA") {
      const tail4 = Number(s.slice(-4));
      const d1 = tail4 % 10;
      const d2 = Math.floor(tail4 / 10) % 10;
      const d3 = Math.floor(tail4 / 100) % 10;
      const d4 = Math.floor(tail4 / 1000) % 10;
      const base = cardinal(s);
      if (tail4 === 0) return base + "わ";
      if (d1 === 3) return base + "ば";
      if (d1 === 6 && base.endsWith("ろく")) return base.slice(0, -1) + "っぱ";
      if (d1 === 0 && d2 !== 0 && base.endsWith("じゅう")) return base.slice(0, -2) + "ゅっぱ";
      if (d1 === 0 && d2 === 0 && d3 !== 0 && base.endsWith("く")) return base.slice(0, -1) + "っぱ";
      if (d1 === 0 && d2 === 0 && d3 === 0 && d4 !== 0) return base + "ば";
      return base + "わ";
    }

    const base = cardinal(s);
    const tail4 = Number(s.slice(-4));
    if (tail4 === 0) return base + reading;
    const d1 = tail4 % 10;
    const d2 = Math.floor(tail4 / 10) % 10;
    const d3 = Math.floor(tail4 / 100) % 10;
    const d4 = Math.floor(tail4 / 1000) % 10;

    if (cls === "JI") {
      if (d1 === 4 && base.endsWith("よん")) return base.slice(0, -1) + reading;
      if (d1 === 7 && base.endsWith("なな")) return base.slice(0, -2) + "しち" + reading;
      if (d1 === 9 && base.endsWith("きゅう")) return base.slice(0, -3) + "く" + reading;
      return base + reading;
    }

    if (cls === "JIKAN") {
      if (d1 === 4 && base.endsWith("よん")) return base.slice(0, -1) + reading;
      if (d1 === 9 && base.endsWith("きゅう")) return base.slice(0, -3) + "く" + reading;
      return base + reading;
    }

    if (cls === "N4" || cls === "YEN") {
      if (d1 === 4 && base.endsWith("よん")) return base.slice(0, -1) + reading;
      return base + reading;
    }

    if (cls === "PLAIN") return base + reading;

    const isH = cls === "H_B" || cls === "H_P" || cls === "H_P4";
    const isK = cls === "K_G" || cls === "K_GEM";
    const pRead = isH ? firstReplace(reading, P_MAP) : reading;

    if (d1 !== 0) {
      if (d1 === 1 && base.endsWith("いち")) return base.slice(0, -1) + "っ" + pRead;
      if (d1 === 6 && (isH || isK) && base.endsWith("ろく")) return base.slice(0, -1) + "っ" + pRead;
      if (d1 === 8 && base.endsWith("はち")) return base.slice(0, -1) + "っ" + pRead;
      if (d1 === 3) {
        if (cls === "H_B") return base + firstReplace(reading, B_MAP);
        if (cls === "H_P" || cls === "H_P4") return base + pRead;
        if (cls === "K_G") return base + firstReplace(reading, G_MAP);
        if (cls === "S_Z") return base + firstReplace(reading, Z_MAP);
      }
      if (d1 === 4 && cls === "H_P4") return base + pRead;
      return base + reading;
    }

    if (d2 !== 0) {
      if (base.endsWith("じゅう")) return base.slice(0, -2) + "ゅっ" + pRead;
      return base + reading;
    }

    if (d3 !== 0) {
      if ((isH || isK) && base.endsWith("く")) return base.slice(0, -1) + "っ" + pRead;
      return base + reading;
    }

    if (d4 !== 0) {
      if (cls === "H_B") return base + firstReplace(reading, B_MAP);
      if (cls === "H_P" || cls === "H_P4") return base + pRead;
      if (cls === "K_G") return base + firstReplace(reading, G_MAP);
      if (cls === "S_Z") return base + firstReplace(reading, Z_MAP);
    }
    return base + reading;
  }

  function readCounter(raw, counter, clsOverride = "") {
    let sign = "";
    if (raw.startsWith("+")) {
      sign = "プラス";
      raw = raw.slice(1);
    } else if (raw.startsWith("-")) {
      sign = "マイナス";
      raw = raw.slice(1);
    }
    const [reading, baseCls] = COUNTERS[counter];
    const cls = clsOverride || baseCls;
    if (raw.includes(".")) return sign + decimal(raw) + reading;
    return sign + readCounterInt(raw, reading, cls);
  }

  function readScaleExpr(raw, scaleChar, counter = "") {
    let sign = "";
    if (raw.startsWith("+")) {
      sign = "プラス";
      raw = raw.slice(1);
    } else if (raw.startsWith("-")) {
      sign = "マイナス";
      raw = raw.slice(1);
    }
    const scaleRead = SCALE_KANJI[scaleChar];
    let head;
    if (raw.includes(".")) {
      head = decimal(raw) + scaleRead;
    } else {
      const s = stripLeadingZeros(raw);
      if (!s) head = "ゼロ" + scaleRead;
      else if (s.length <= 4) head = attachScale(Number(s), scaleRead);
      else head = cardinal(s) + scaleRead;
    }
    if (counter) return sign + head + COUNTERS[counter][0];
    return sign + head;
  }

  function readUnitNumber(raw, unit) {
    if (unit === "min") return readCounter(raw, "分");
    const zeroWord = (unit === "°C" || unit === "°F" || unit === "°") ? "れい" : "ゼロ";
    return decimal(raw, zeroWord) + UNITS[unit];
  }

  const ROMAN_VALID = /^m{0,3}(?:cm|cd|d?c{0,3})(?:xc|xl|l?x{0,3})(?:ix|iv|v?i{0,3})$/;
  const ROMAN_VALS = toNullMap({ i: 1, v: 5, x: 10, l: 50, c: 100, d: 500, m: 1000 });

  function romanValue(raw) {
    let expanded = "";
    for (let i = 0; i < raw.length; i++) {
      const c = raw[i];
      expanded += UNICODE_ROMAN[c] !== undefined ? UNICODE_ROMAN[c] : c;
    }
    const s = asciiLower(expanded);
    if (!s || !ROMAN_VALID.test(s)) return 0;
    let total = 0;
    let largest = 0;
    for (let i = s.length - 1; i >= 0; i--) {
      const v = ROMAN_VALS[s[i]];
      if (v < largest) total -= v;
      else {
        total += v;
        largest = v;
      }
    }
    return total;
  }

  function readLatin(word) {
    const low = asciiLower(word);
    if (LATIN_LEX[low] !== undefined) return LATIN_LEX[low];
    let out = "";
    for (let i = 0; i < low.length; i++) {
      const name = LETTER_NAMES[low[i]];
      if (name !== undefined) out += name;
    }
    return out;
  }

  function validDate(year, month, day) {
    if (month < 1 || month > 12) return false;
    const leap = year === 0 || (year % 4 === 0 && (year % 100 !== 0 || year % 400 === 0));
    const days = [31, leap ? 29 : 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];
    return day >= 1 && day <= days[month - 1];
  }

  function readMonth(m) {
    return (m >= 1 && m <= 12) ? MONTHS[m] : cardinal(String(m)) + "がつ";
  }

  function readCalDay(d) {
    return readCounterInt(String(d), "にち", "DAY_CAL");
  }

  function readClock(hStr, mStr = "", sStr = "", ampm = "") {
    let prefix = "";
    if (ampm) {
      const low = asciiLower(ampm.replace(/\./g, ""));
      if (low === "am" || low === "午前") prefix = "ごぜん";
      else if (low === "pm" || low === "午後") prefix = "ごご";
    }
    let out = prefix + readCounterInt(hStr, "じ", "JI");
    if (mStr) {
      const mVal = Number(mStr);
      if (mVal !== 0 || sStr) out += readCounterInt(String(mVal), "ふん", "H_P4");
    }
    if (sStr) out += readCounterInt(String(Number(sStr)), "びょう", "PLAIN");
    return out;
  }

  function readMoney(sym, numRaw, scale = "") {
    const [major, minor] = CURRENCIES[sym];
    let sign = "";
    if (numRaw.startsWith("+")) {
      sign = "プラス";
      numRaw = numRaw.slice(1);
    } else if (numRaw.startsWith("-")) {
      sign = "マイナス";
      numRaw = numRaw.slice(1);
    }
    if (scale) return sign + readScaleExpr(numRaw, scale) + major;
    const dot = numRaw.indexOf(".");
    if (dot !== -1) {
      const whole = numRaw.slice(0, dot);
      const frac = numRaw.slice(dot + 1);
      if (minor && frac.length >= 1 && frac.length <= 2) {
        const wS = stripLeadingZeros(whole);
        const cVal = Number(frac.padEnd(2, "0"));
        const parts = [];
        if (wS) {
          parts.push(major === "えん" ? readCounterInt(wS, major, "YEN") : cardinal(wS) + major);
        }
        if (cVal) parts.push(cardinal(String(cVal)) + minor);
        return sign + (parts.length ? parts.join("") : "ゼロ" + major);
      }
      return sign + decimal(numRaw) + major;
    }
    if (major === "えん") return sign + readCounterInt(numRaw, "えん", "YEN");
    return sign + cardinal(numRaw) + major;
  }

  function readFraction(numRaw, denRaw, wholeRaw = "") {
    let sign = "";
    if (wholeRaw.startsWith("-")) {
      sign = "マイナス";
      wholeRaw = wholeRaw.slice(1);
    } else if (wholeRaw.startsWith("+")) {
      sign = "プラス";
      wholeRaw = wholeRaw.slice(1);
    } else if (!wholeRaw && numRaw.startsWith("-")) {
      sign = "マイナス";
      numRaw = numRaw.slice(1);
    } else if (!wholeRaw && numRaw.startsWith("+")) {
      sign = "プラス";
      numRaw = numRaw.slice(1);
    }
    const n = stripLeadingZeros(numRaw) || "0";
    const d = stripLeadingZeros(denRaw) || "0";
    if (d === "0") return sign + cardinal(n) + "スラッシュゼロ";
    const body = cardinal(d) + "ぶんの" + cardinal(n);
    if (wholeRaw) return sign + cardinal(wholeRaw) + "と" + body;
    return sign + body;
  }

  function readDaijiNum(seq) {
    let mapped = "";
    for (let i = 0; i < seq.length; i++) {
      const c = seq[i];
      mapped += DAIJI_MAP[c] !== undefined ? DAIJI_MAP[c] : c;
    }
    let total = 0n;
    let section = 0n;
    let num = 0n;
    for (let i = 0; i < mapped.length; i++) {
      const ch = mapped[i];
      const code = ch.charCodeAt(0);
      if (code >= 48 && code <= 57) {
        num = num * 10n + BigInt(code - 48);
      } else if (ch === "十") {
        section += (num || 1n) * 10n;
        num = 0n;
      } else if (ch === "百") {
        section += (num || 1n) * 100n;
        num = 0n;
      } else if (ch === "千") {
        section += (num || 1n) * 1000n;
        num = 0n;
      } else if (ch === "万") {
        total += ((section + num) || 1n) * 10_000n;
        section = 0n;
        num = 0n;
      } else if (ch === "億") {
        total += ((section + num) || 1n) * 100_000_000n;
        section = 0n;
        num = 0n;
      } else if (ch === "兆") {
        total += ((section + num) || 1n) * 1_000_000_000_000n;
        section = 0n;
        num = 0n;
      }
    }
    total += section + num;
    return total.toString();
  }

  const WEB_SYM = toNullMap({
    ".": "ドット", "@": "アット", "/": "スラッシュ", "-": "ハイフン",
    "_": "アンダースコア", "+": "プラス", ":": "コロン", "?": "クエスチョン",
    "&": "アンド", "=": "イコール", "#": "シャープ", "%": "パーセント",
    "〜": "チルダ",
  });
  const WEB_PIECE_RE = /[A-Za-z]{1,64}|[0-9]{1,32}|[^A-Za-z0-9]/g;

  function readWeb(raw) {
    const pieces = raw.match(WEB_PIECE_RE) || [];
    const out = [];
    for (const piece of pieces) {
      const c0 = piece.charCodeAt(0);
      if (c0 >= 48 && c0 <= 57) {
        out.push(readIdDigits(piece));
      } else if ((c0 >= 65 && c0 <= 90) || (c0 >= 97 && c0 <= 122)) {
        const low = asciiLower(piece);
        if (low === "http" || low === "https" || low === "www") {
          let spelled = "";
          for (let i = 0; i < low.length; i++) spelled += LETTER_NAMES[low[i]];
          out.push(spelled);
        } else {
          out.push(readLatin(piece));
        }
      } else {
        out.push(WEB_SYM[piece] !== undefined ? WEB_SYM[piece] : "");
      }
    }
    return out.join("");
  }

  // ---- Compiled bounded regexes (identical to Python) ----

  const RUBY_TAG = /<ruby(?![A-Za-z0-9_])[^>]{0,120}>([\s\S]{0,400}?)<\/ruby>/gi;
  const RP_TAG = /<rp(?![A-Za-z0-9_])[^>]{0,60}>[\s\S]{0,80}?<\/rp>/gi;
  const RT_TAG = /<rt(?![A-Za-z0-9_])[^>]{0,60}>([\s\S]{0,160}?)<\/rt>/gi;
  const BLOCK_TAG = /<\/(?:p|div|h[1-6]|li|blockquote|section|article|tr)>|<br[ \t\n\r\f\v]{0,8}\/?>/gi;
  const ANY_TAG = /<\/?[a-zA-Z][a-zA-Z0-9]{0,20}(?:[ \t\n\r\f\v][^<>]{0,200})?>/g;
  const AOZORA_NOTE = /［＃[^］\n]{0,120}］/g;
  const AOZORA_RUBY_BAR = /[｜|][^｜|\n《》]{1,20}《([ぁ-ゖァ-ヶー]{1,30})》/g;
  const AOZORA_RUBY_KANJI = /(?<![0-9０-９])[㐀-䶿一-鿿々ヶヵ]{1,12}《([ぁ-ゖァ-ヶー]{1,30})》/g;
  const PAREN_RUBY_BAR = /[｜|][^｜|\n()（）]{1,20}[（(]([ぁ-ゖァ-ヶー]{1,30})[）)]/g;
  const PAREN_RUBY_NUM = /(?<![0-9０-９])[0-9０-９]{1,2}[日月歳人個本冊回階番][（(]([ぁ-ゖァ-ヶー]{1,15})[）)]/g;
  const PAREN_RUBY_KANJI = /(?<![0-9０-９])[㐀-䶿一-鿿々ヶヵ]{1,12}[（(]([ぁ-ゖァ-ヶー]{1,20})[）)]/g;
  const CITATION = /\[[0-9,， \-]{1,30}\]/g;
  const LATIN_GLOSS = /(?<=[ぁ-ゖァ-ヶー㐀-䶿一-鿿々]) ?[（(][A-Za-z][A-Za-z .,'\-]{0,50}[）)]/g;

  const DAIJI_SEQ = /(?:[壱壹弐貳参參肆伍陸漆捌玖拾佰阡仟萬]{2,20}|[壱壹弐貳肆伍漆捌玖][一二三四五六七八九十百千万億兆壱壹弐貳参參肆伍陸漆捌玖拾佰阡仟萬]{0,19})(?=[円万億兆萬千百十])|[壱壹弐貳参參肆伍陸漆捌玖][拾佰阡仟萬][一二三四五六七八九十百千万億兆壱壹弐貳参參肆伍陸漆捌玖拾佰阡仟萬]{0,18}/g;
  const THOUSANDS_COMMA = /(?<![0-9])[0-9]{1,3}(?:,[0-9]{3}){1,6}(?![0-9])/g;

  const NUM = String.raw`[0-9]{1,24}(?:\.[0-9]{1,16})?`;
  const SNUM = String.raw`[+-]?(?:[0-9]{1,24}(?:\.[0-9]{1,16})?|(?<![0-9A-Za-z])\.[0-9]{1,16})`;
  const ROMAN_CHARS = String.raw`[IVXLCDMⅠ-ⅫⅬⅭⅮⅯⅰ-ⅻⅼⅽⅾⅿ]{1,15}`;
  const UNI_ROMAN_SEQ = /[Ⅰ-ⅫⅬⅭⅮⅯⅰ-ⅻⅼⅽⅾⅿ]{1,12}/g;

  const DOMAIN_PREFIX = String.raw`(?:[A-Za-z0-9](?:[A-Za-z0-9\-]{0,61}[A-Za-z0-9])?\.){1,8}`;
  const DOMAIN_END = String.raw`(?![A-Za-z0-9_\-])`;
  const DOMAIN = DOMAIN_PREFIX + String.raw`[A-Za-z]{2,63}` + DOMAIN_END;
  const BARE_DOMAIN = DOMAIN_PREFIX + String.raw`(?:com|org|net|edu|gov|io|jp|co\.jp)` + DOMAIN_END;
  const WEB_TAIL = String.raw`(?:[/?#][A-Za-z0-9_〜%./?&=+#:@\-]{0,120}[A-Za-z0-9_〜%/#=+\-]|/)?`;
  const WEB_RE = new RegExp(
    String.raw`[A-Za-z0-9_+%\-][A-Za-z0-9_.+%\-]{0,63}@${DOMAIN}|(?:https?://|www\.)${DOMAIN}${WEB_TAIL}|https?://localhost(?![A-Za-z0-9_])${WEB_TAIL}|${BARE_DOMAIN}${WEB_TAIL}`,
    "gi"
  );

  const ISBN_RE = /ISBN(?:-1[03])?[: ]{0,3}([0-9][0-9 \-]{8,22}[0-9Xx])/g;
  const POSTAL_RE = /〒 ?([0-9]{3})-([0-9]{4})(?![0-9])/g;
  const PHONE_RE = /(?<![0-9])(?:\+81[- ]?(?:[1-9][0-9]{0,3}[- ][0-9]{1,4}[- ][0-9]{3,4})|0[0-9]{1,4}-[0-9]{1,4}-[0-9]{3,4}|0[0-9]{1,4}\([0-9]{1,4}\)[0-9]{3,4}|\(0[0-9]{1,4}\) ?[0-9]{1,4}-[0-9]{3,4})(?![0-9])/g;

  const HEADING_COUNTERS = "章巻節回部編篇幕場話条項";
  const DAI_HEADING_RE = new RegExp(
    String.raw`第(${ROMAN_CHARS}|[0-9]{1,8})([${HEADING_COUNTERS}])( {1,4})?(?![A-Za-z0-9])`,
    "g"
  );
  const DAI_KANJI_HEADING_RE = new RegExp(
    String.raw`(第[一二三四五六七八九十百千]{1,8}[${HEADING_COUNTERS}]) {1,4}(?=[^\n、。？！])`,
    "g"
  );
  const REGNAL_ALT = REGNAL_NAMES.map(escapeRegExp).join("|");
  const REGNAL_RE = new RegExp(
    String.raw`(${REGNAL_ALT}) ?(${ROMAN_CHARS}|[0-9]{1,3})(世)?(?![A-Za-z0-9])`,
    "g"
  );
  const ROMAN_PREF_ALT = ROMAN_PREFIXES.map(escapeRegExp).join("|");
  const ROMAN_PREF_RE = new RegExp(
    String.raw`(${ROMAN_PREF_ALT}) ?(${ROMAN_CHARS})(?![A-Za-z0-9])`,
    "g"
  );
  const EN_HEADING_ROMAN_RE = new RegExp(
    String.raw`(Chapter|Part|Book|Volume|Vol\.|Act|Scene|Section|Ch\.) ?(${ROMAN_CHARS})(?![A-Za-z0-9])`,
    "gi"
  );
  const WW_RE = /(?<![A-Za-z])WW(II|I)(?![A-Za-z])/g;
  const DAI_WAR_RE = new RegExp(String.raw`第(${ROMAN_CHARS})次(?![A-Za-z0-9])`, "g");
  const LINE_ROMAN_RE = new RegExp(String.raw`(^|\n) ?(${ROMAN_CHARS})\. {1,4}`, "g");
  const LINE_OUTLINE_RE = /(^|\n) ?([0-9]{1,4}(?:\.[0-9]{1,4}){1,5}) {1,4}/g;
  const LINE_NUM_DOT_RE = /(^|\n) ?([0-9]{1,4})\. {1,4}/g;
  const LINE_PAREN_NUM_RE = /(^|\n) ?\(([0-9]{1,4}|[一二三四五六七八九十]{1,3})\) {0,4}/g;

  const ERA_ALT = Object.keys(ERAS).join("|");
  const ERA_DATE_RE = new RegExp(
    String.raw`(${ERA_ALT})(元|[0-9]{1,2})年(?:([0-9]{1,2})月(?:([0-9]{1,2})日)?)?`,
    "g"
  );
  const ISO_DATE_RE = /(?<![0-9])([0-9]{4})[-/.]([0-9]{1,2})[-/.]([0-9]{1,2})(?![0-9])/g;
  const YMD_RE = /(?<![0-9])([0-9]{1,4})年([0-9]{1,2})月([0-9]{1,2})日/g;
  const YM_RE = /(?<![0-9])([0-9]{1,4})年([0-9]{1,2})月/g;
  const MD_RANGE_MD_RE = /(?<![0-9])([0-9]{1,2})月([0-9]{1,2})日 ?[〜–—-] ?([0-9]{1,2})月([0-9]{1,2})日/g;
  const MD_RANGE_D_RE = /(?<![0-9])([0-9]{1,2})月([0-9]{1,2})日 ?[〜–—-] ?([0-9]{1,2})日/g;
  const MD_RE = /(?<![0-9])([0-9]{1,2})月([0-9]{1,2})日/g;
  const MONTH_REL_DAY_RE = /(毎月|今月|来月|先月|翌月|前月|同月)([0-9]{1,2})日/g;
  const MONTH_RANGE_RE = /(?<![0-9])([0-9]{1,2})月 ?[〜–—-] ?([0-9]{1,2})月/g;
  const YEAR_RANGE_RE = /(?<![0-9])([0-9]{1,4})年? ?[〜–—-] ?([0-9]{1,4})年/g;
  const DECADE_EN_RE = /(?<![0-9])(?:([12][0-9])([0-9]0)'?s|'([0-9]0)s)(?![A-Za-z])/g;
  const SLASH_DATE_WEEK_RE = /(?<![0-9/])([0-9]{1,2})\/([0-9]{1,2}) ?\(([月火水木金土日])(?:曜|曜日)?\)/g;
  const MONTH_ONLY_RE = /(?<![0-9])(0?[1-9]|1[0-2])月/g;

  const AMPM = String.raw`(?:a\.m\.|p\.m\.|AM|PM|am|pm)`;
  const CLOCK_RANGE_RE = new RegExp(
    String.raw`(午前|午後|${AMPM})? ?([0-9]{1,2}):([0-5][0-9])(?: ?(${AMPM}))? ?[〜–—-] ?(午前|午後|${AMPM})? ?([0-9]{1,2}):([0-5][0-9])(?: ?(${AMPM}))?(?![0-9:])`,
    "g"
  );
  const JI_RANGE_RE = /(午前|午後)? ?([0-9]{1,2})時(?!間)(?:(半)|([0-9]{1,2})分)? ?[〜–—-] ?(午前|午後)? ?([0-9]{1,2})時(?!間)(?:(半)|([0-9]{1,2})分)?/g;
  const CLOCK_RE = new RegExp(
    String.raw`(午前|午後|${AMPM})? ?([0-9]{1,2}):([0-5][0-9])(?::([0-5][0-9]))?(?: ?(${AMPM}))?(?![0-9:])`,
    "g"
  );
  const AMPM_HOUR_RE = new RegExp(
    String.raw`(?<![A-Za-z0-9])(?:(${AMPM}) ?([0-9]{1,2})|([0-9]{1,2}) ?(${AMPM}))(?![A-Za-z0-9:])`,
    "g"
  );
  const JI_FULL_RE = /(午前|午後)? ?([0-9]{1,2})時(?!間)(?:(半)|([0-9]{1,2})分(?:([0-9]{1,2})秒)?)?/g;

  const SPEED_ALT = sortKeys(Object.keys(SPEED_UNITS)).map(escapeRegExp).join("|");
  const SPEED_RANGE_RE = new RegExp(
    String.raw`(?<![0-9\-])(${SNUM}) ?[〜–—-] ?(${SNUM}) ?(${SPEED_ALT})(?![A-Za-z])`,
    "g"
  );
  const SPEED_RE = new RegExp(String.raw`(${SNUM}) ?(${SPEED_ALT})(?![A-Za-z])`, "g");

  const CURR_SYMS = sortKeys(Object.keys(CURRENCIES));
  const CURR_PREFIX_ALT = CURR_SYMS.map(escapeRegExp).join("|");
  const CURR_RANGE_RE = new RegExp(
    String.raw`([+-]?)(${CURR_PREFIX_ALT}) ?(${NUM})([京兆億万])? ?[〜–—-] ?([+-]?)(${CURR_PREFIX_ALT})? ?(${NUM})([京兆億万])?(?![A-Za-z0-9])`,
    "g"
  );
  const CURR_PREFIX_RE = new RegExp(
    String.raw`([+-]?)(${CURR_PREFIX_ALT}) ?([+-]?)(${NUM})([京兆億万])?(?![A-Za-z])`,
    "g"
  );
  const CURR_SUFFIX_ALT = String.raw`USD|CAD|AUD|HKD|TWD|RMB|CNY|EUR|GBP|JPY|KRW|\$|€|£|¥|₩`;
  const CURR_SUFFIX_RE = new RegExp(
    String.raw`(${SNUM})([京兆億万])? ?(${CURR_SUFFIX_ALT})(?![A-Za-z])`,
    "g"
  );

  const UNIT_ALT = sortKeys(Object.keys(UNITS)).map(escapeRegExp).join("|");
  const COUNTER_ALT = sortKeys(Object.keys(COUNTERS)).map(escapeRegExp).join("|");

  const PCT_RANGE_RE = new RegExp(
    String.raw`(?<![0-9\-])(${SNUM}) ?(%pt|%p|%|‰)? ?[〜–—-] ?(${SNUM}) ?(%pt|%p|%|‰)`,
    "g"
  );
  const UNIT_RANGE_RE = new RegExp(
    String.raw`(?<![0-9\-])(${SNUM}) ?(${UNIT_ALT})? ?[〜–—-] ?(${SNUM}) ?(${UNIT_ALT})(?![A-Za-z])`,
    "g"
  );
  const COUNTER_RANGE_RE = new RegExp(
    String.raw`(?<![0-9\-])(${SNUM})(${COUNTER_ALT})? ?[〜–—-] ?(${SNUM})(${COUNTER_ALT})`,
    "g"
  );
  const NUM_TILDE_RANGE_RE = new RegExp(String.raw`(?<![0-9])(${SNUM}) ?[〜–—] ?(${SNUM})`, "g");
  const NUM_HYPHEN_RANGE_RE = new RegExp(
    String.raw`(?<![0-9A-Za-z.=+\-/])(${NUM}) ?- ?(${NUM})(?![0-9A-Za-z=\-/])`,
    "g"
  );
  const EQ_MINUS_RE = /(?<=[0-9]) ?- ?(?=[0-9]{1,12}(?:[0-9 .+\-×÷]{0,20})?=)/g;

  const KANJI_FRAC_RE = /([0-9]{1,12})分の([0-9]{1,12})/g;
  const MIXED_FRAC_RE = /([+-]?[0-9]{1,12}) {1,3}([0-9]{1,12})\/([0-9]{1,12})(?![0-9/])/g;
  const FRAC_RE = /([+-]?[0-9]{1,12})\/([0-9]{1,12})(?![0-9/])/g;
  const RATIO_RE = /(?<![0-9:])([0-9]{1,12}):([0-9]{1,12})(?![0-9:])/g;

  const NO_REF_RE = /(?<![A-Za-z])No\.? ?([0-9]{1,16})(?![0-9])/gi;
  const PAGE_REF_RE = /(?<![A-Za-z])(pp?)\. ?([0-9]{1,8})(?![0-9])/g;
  const VOL_REF_RE = /(?<![A-Za-z])Vol\.? ?([0-9]{1,6})(?![0-9])/gi;
  const FIG_REF_RE = /(?<![A-Za-z])Fig\.? ?([0-9]{1,6})(?![0-9])/gi;
  const ID_PREF_ALT = ID_CONTEXT.map(escapeRegExp).join("|");
  const ID_PREF_RE = new RegExp(
    String.raw`(${ID_PREF_ALT}|ID|TEL|FAX)[:はの ]{0,3}([0-9]{2,24})(?![0-9.])`,
    "g"
  );
  const CIRCLED_RE = /[①-⑳]/g;

  const PCT_RE = new RegExp(String.raw`(${SNUM}) ?(%pt|%p|%|‰)`, "g");
  const AMP_UNIT_RE = new RegExp(String.raw`(${SNUM}) ?A(?![A-Za-z])`, "g");
  const UNIT_RE = new RegExp(String.raw`(${SNUM}) ?(${UNIT_ALT})(?![A-Za-z])`, "g");
  const DAI_NUM_COUNTER_RE = new RegExp(String.raw`第([0-9]{1,12})(${COUNTER_ALT})?`, "g");
  const SCALE_COUNTER_RE = new RegExp(String.raw`(${SNUM})([京兆億万])(${COUNTER_ALT})?`, "g");
  const NUM_COUNTER_RE = new RegExp(String.raw`(${SNUM})(${COUNTER_ALT})`, "g");
  const BARE_NUM_RE = new RegExp(String.raw`(${SNUM})`, "g");

  const ABBREV_ALT = sortKeys(Object.keys(ABBREVIATIONS)).map(escapeRegExp).join("|");
  const ABBREV_RE = new RegExp(String.raw`(?<![A-Za-z])(${ABBREV_ALT})\.`, "gi");
  const INITIALISM_RE = /(?<![A-Za-z])(?:[A-Za-z]\.){2,10}(?![A-Za-z])/g;
  const AMP_INIT_RE = /(?<![A-Za-z])([A-Za-z]{1,4})(?:&([A-Za-z]{1,4})){1,4}(?![A-Za-z])/g;
  const HYPHEN_LEX_ALT = sortKeys(Object.keys(LATIN_LEX).filter((k) => k.includes("-")))
    .map(escapeRegExp).join("|");
  const HYPHEN_LEX_RE = HYPHEN_LEX_ALT
    ? new RegExp(String.raw`(?<![A-Za-z])(${HYPHEN_LEX_ALT})(?![A-Za-z])`, "gi")
    : null;
  const LATIN_WORD_RE = /[A-Za-z]{1,64}/g;

  const BRACKET_LABEL_RE = /【([^】\n]{1,60})】(?=[ぁ-ゖァ-ヶー㐀-䶿一-鿿々])/g;
  const ADJ_QUOTES_RE = /」「/g;
  const QUOTES_RE = /[「」『』"'“”‘’《》〈〉【】〔〕〖〗]/g;
  const PARENS_MID_RE = /(?<=[ぁ-ゖァ-ヶー㐀-䶿一-鿿々])\((?=[^)\n]{1,120}\))/g;
  const PARENS_END_RE = /\)(?=[ぁ-ゖァ-ヶー㐀-䶿一-鿿々])/g;
  const KANA_TILDE_RE = /(?<=[ぁ-ゖァ-ヶー])〜/g;
  const KATA_DOT_RE = /(?<=[ァ-ヶー])・(?=[ァ-ヶー])/g;
  const PAUSE_RE = /\.{2,16}|…{1,16}|‥{1,16}|—{1,16}|―{1,16}|─{1,16}|-{2,16}/g;
  const NEWLINE_RE = /([^\n])\n{1,32}(?=[^\n])/g;
  const NON_OUTPUT_RE = /[^ぁ-ゖァ-ヶー㐀-䶿一-鿿々、。？！]/g;

  const FINAL_SYM = toNullMap({
    ",": "、", ".": "。", "?": "？", "!": "！", ";": "、", ":": "、",
    "・": "、", "×": "かける", "÷": "わる", "±": "プラスマイナス",
    "=": "イコール", "+": "プラス", "&": "アンド", "%": "パーセント", "‰": "パーミル",
  });
  const FINAL_SYM_RE = /[,.\?!;:・×÷±=+&%‰]/g;

  const HEAD_MAP = toNullMap({
    chapter: "チャプター", "ch.": "チャプター", part: "パート",
    book: "ブック", volume: "ボリューム", "vol.": "ボリューム",
    act: "まく", scene: "ば", section: "セクション",
  });
  const WEEK_MAP = toNullMap({
    "月": "げつようび", "火": "かようび", "水": "すいようび", "木": "もくようび",
    "金": "きんようび", "土": "どようび", "日": "にちようび",
  });

  function stripRuby(_, innerRaw) {
    const inner = innerRaw.replace(RP_TAG, "");
    const rts = [];
    for (const m of inner.matchAll(RT_TAG)) {
      rts.push(m[1].replace(ANY_TAG, ""));
    }
    if (rts.length) return rts.join("");
    return inner.replace(ANY_TAG, "");
  }

  function decodeEntities(text) {
    return text
      .replaceAll("&nbsp;", " ")
      .replaceAll("&quot;", '"')
      .replaceAll("&apos;", "'")
      .replaceAll("&lt;", "<")
      .replaceAll("&gt;", ">")
      .replaceAll("&amp;", "&");
  }

  function tidyPunctuation(text) {
    const out = [];
    for (let i = 0; i < text.length; i++) {
      const ch = text[i];
      if (ch === "、" || ch === "。" || ch === "？" || ch === "！") {
        if (!out.length) {
          if (ch === "？" || ch === "！") out.push(ch);
          continue;
        }
        const prev = out[out.length - 1];
        if (ch === prev) continue;
        if (ch === "、" && (prev === "。" || prev === "？" || prev === "！")) continue;
        if ((ch === "。" || ch === "？" || ch === "！") && prev === "、") {
          out[out.length - 1] = ch;
          continue;
        }
        out.push(ch);
      } else {
        out.push(ch);
      }
    }
    return out.join("");
  }

  function hasContextBefore(text, pos, words, window = 18) {
    let before = text.slice(Math.max(0, pos - window), pos);
    for (const sep of ["。", "？", "！", "\n"]) {
      const idx = before.lastIndexOf(sep);
      if (idx !== -1) before = before.slice(idx + 1);
    }
    for (let i = 0; i < words.length; i++) {
      if (before.includes(words[i])) return true;
    }
    return false;
  }

  function pctWord(tok) {
    if (tok === "%pt" || tok === "%p") return "パーセントポイント";
    return tok === "‰" ? "パーミル" : "パーセント";
  }

  function normalize(text) {
    if (typeof text !== "string" || !text) return "";

    let s = preprocessChars(text);
    if (!s) return "";

    if (s.includes("<")) {
      s = s.replace(RUBY_TAG, stripRuby);
      s = s.replace(BLOCK_TAG, "\n");
      s = s.replace(ANY_TAG, "");
    }
    if (s.includes("&")) s = decodeEntities(s);
    if (s.includes("［")) s = s.replace(AOZORA_NOTE, "");
    if (s.includes("《")) {
      s = s.replace(AOZORA_RUBY_BAR, (_, g1) => g1);
      s = s.replace(AOZORA_RUBY_KANJI, (_, g1) => g1);
    }
    if (s.includes("(") || s.includes("（")) {
      s = s.replace(PAREN_RUBY_BAR, (_, g1) => g1);
      s = s.replace(PAREN_RUBY_NUM, (_, g1) => g1);
      s = s.replace(PAREN_RUBY_KANJI, (_, g1) => g1);
      s = s.replace(LATIN_GLOSS, "");
    }
    if (s.includes("[")) s = s.replace(CITATION, "");

    s = foldWidth(s);
    s = s.replace(DAIJI_SEQ, (m) => readDaijiNum(m));
    s = s.replace(THOUSANDS_COMMA, (m) => m.replaceAll(",", ""));

    if (s.includes("@") || s.includes("://") || s.includes("www.") || s.includes(".")) {
      s = s.replace(WEB_RE, (m) => readWeb(m));
    }

    if (s.includes("ISBN")) {
      s = s.replace(ISBN_RE, (_, g1) => {
        const parts = g1.trim().split(/[- ]{1,16}/).filter(Boolean);
        const spoken = parts.map((p) => {
          let out = "";
          for (let i = 0; i < p.length; i++) {
            const c = p[i];
            if (c === "X" || c === "x") out += "エックス";
            else if (c >= "0" && c <= "9") out += DIGITS_ID[c.charCodeAt(0) - 48];
          }
          return out;
        });
        return "アイエスビーエヌ" + spoken.join("、");
      });
    }

    if (s.includes("〒")) {
      s = s.replace(POSTAL_RE, (_, g1, g2) => "ゆうびんばんごう" + readIdDigits(g1) + "、" + readIdDigits(g2));
    }

    s = s.replace(PHONE_RE, (m) => m.split(/[- ()+]{1,16}/).filter(Boolean).map(readIdDigits).join("、"));

    s = s.replace(DAI_HEADING_RE, (m, numTok, ctr, sp, offset, whole) => {
      let valStr;
      if (numTok[0] >= "0" && numTok[0] <= "9") {
        valStr = numTok;
      } else {
        const v = romanValue(numTok);
        if (!v) return m;
        valStr = String(v);
      }
      const afterCh = whole.slice(offset + m.length, offset + m.length + 1);
      const pause = sp && afterCh && !"\n、。？！".includes(afterCh) ? "、" : "";
      return "だい" + readCounter(valStr, ctr) + pause;
    });

    s = s.replace(DAI_KANJI_HEADING_RE, (_, g1) => g1 + "、");

    s = s.replace(REGNAL_RE, (m, name, numTok, sei) => {
      let valStr;
      if (numTok[0] >= "0" && numTok[0] <= "9") {
        valStr = numTok;
      } else {
        const v = romanValue(numTok);
        if (!v) return m;
        valStr = String(v);
      }
      return sei ? name + readCounter(valStr, "世") : name + cardinal(valStr);
    });

    s = s.replace(ROMAN_PREF_RE, (m, pref, numTok) => {
      const v = romanValue(numTok);
      return v ? pref + cardinal(String(v)) : m;
    });

    s = s.replace(EN_HEADING_ROMAN_RE, (m, head, numTok) => {
      const v = romanValue(numTok);
      if (!v) return m;
      const low = asciiLower(head);
      return (HEAD_MAP[low] !== undefined ? HEAD_MAP[low] : readLatin(head)) + cardinal(String(v));
    });

    s = s.replace(WW_RE, (_, g1) => (g1 === "II" ? "だいにじせかいたいせん" : "だいいちじせかいたいせん"));
    s = s.replace(DAI_WAR_RE, (m, g1) => {
      const v = romanValue(g1);
      return v ? "だい" + cardinal(String(v)) + "じ" : m;
    });
    s = s.replace(LINE_ROMAN_RE, (m, g1, g2) => {
      const v = romanValue(g2);
      return v ? g1 + cardinal(String(v)) + "、" : m;
    });
    s = s.replace(LINE_OUTLINE_RE, (_, g1, g2) => g1 + g2.split(".").map(cardinal).join("てん") + "、");
    s = s.replace(LINE_NUM_DOT_RE, (_, g1, g2) => g1 + cardinal(g2) + "、");
    s = s.replace(LINE_PAREN_NUM_RE, (_, g1, g2) => g1 + (g2[0] >= "0" && g2[0] <= "9" ? cardinal(g2) : g2) + "、");

    s = s.replace(ERA_DATE_RE, (_, era, yr, mo, dy) => {
      const eraRead = ERAS[era][0];
      const yrRead = yr === "元" ? "がんねん" : readCounter(yr, "年");
      let out = eraRead + yrRead;
      if (mo) {
        out += readMonth(Number(mo));
        if (dy) out += readCalDay(Number(dy));
      }
      return out;
    });

    s = s.replace(ISO_DATE_RE, (m, y, mo, dy) => {
      const yi = Number(y), mi = Number(mo), di = Number(dy);
      if (!validDate(yi, mi, di)) return m;
      return readCounter(String(yi), "年") + readMonth(mi) + readCalDay(di);
    });
    s = s.replace(YMD_RE, (_, y, mo, dy) => readCounter(y, "年") + readMonth(Number(mo)) + readCalDay(Number(dy)));
    s = s.replace(YM_RE, (_, y, mo) => readCounter(y, "年") + readMonth(Number(mo)));
    s = s.replace(
      MD_RANGE_MD_RE,
      (_, m1, d1, m2, d2) => readMonth(Number(m1)) + readCalDay(Number(d1)) + "から" + readMonth(Number(m2)) + readCalDay(Number(d2))
    );
    s = s.replace(
      MD_RANGE_D_RE,
      (_, m1, d1, d2) => readMonth(Number(m1)) + readCalDay(Number(d1)) + "から" + readCalDay(Number(d2))
    );
    s = s.replace(MD_RE, (_, mo, dy) => readMonth(Number(mo)) + readCalDay(Number(dy)));
    s = s.replace(MONTH_REL_DAY_RE, (_, g1, g2) => g1 + readCalDay(Number(g2)));
    s = s.replace(MONTH_RANGE_RE, (_, m1, m2) => readMonth(Number(m1)) + "から" + readMonth(Number(m2)));
    s = s.replace(YEAR_RANGE_RE, (_, y1, y2) => readCounter(y1, "年") + "から" + readCounter(y2, "年"));
    s = s.replace(DECADE_EN_RE, (_, g1, g2, g3) => cardinal(g1 ? g1 + g2 : g3) + "ねんだい");
    s = s.replace(SLASH_DATE_WEEK_RE, (m, mo, dy, wk) => {
      const mi = Number(mo), di = Number(dy);
      if (!validDate(0, mi, di)) return m;
      return readMonth(mi) + readCalDay(di) + WEEK_MAP[wk];
    });
    s = s.replace(MONTH_ONLY_RE, (_, mo) => readMonth(Number(mo)));

    s = s.replace(CLOCK_RANGE_RE, (m, p1, h1, m1, s1, p2, h2, m2, s2) => {
      if (Number(h1) > 23 || Number(h2) > 23) return m;
      return readClock(h1, m1, "", p1 || s1 || "") + "から" + readClock(h2, m2, "", p2 || s2 || "");
    });
    s = s.replace(JI_RANGE_RE, (_, p1, h1, half1, m1, p2, h2, half2, m2) => {
      let t1 = (p1 === "午前" ? "ごぜん" : p1 === "午後" ? "ごご" : "") + readCounter(h1, "時");
      t1 += half1 ? "はん" : (m1 ? readCounter(m1, "分") : "");
      let t2 = (p2 === "午前" ? "ごぜん" : p2 === "午後" ? "ごご" : "") + readCounter(h2, "時");
      t2 += half2 ? "はん" : (m2 ? readCounter(m2, "分") : "");
      return t1 + "から" + t2;
    });
    s = s.replace(CLOCK_RE, (m, pre, h, mi, sec, suf, offset, whole) => {
      if (Number(h) > 23) return m;
      if (!pre && !suf && !sec && hasContextBefore(whole, offset, RATIO_CONTEXT, 16)) return m;
      return readClock(h, mi, sec || "", pre || suf || "");
    });
    s = s.replace(AMPM_HOUR_RE, (m, ap1, h1, h2, ap2) => {
      const h = h1 || h2;
      const ap = ap1 || ap2;
      if (Number(h) > 12) return m;
      return readClock(h, "", "", ap);
    });
    s = s.replace(JI_FULL_RE, (_, pre, h, half, mi, sec) => {
      let out = (pre === "午前" ? "ごぜん" : pre === "午後" ? "ごご" : "") + readCounter(h, "時");
      if (half) out += "はん";
      else if (mi) {
        out += readCounter(mi, "分");
        if (sec) out += readCounter(sec, "秒");
      }
      return out;
    });

    function speedPrefix(whole, pos, unit) {
      const pref = SPEED_UNITS[unit][0];
      const before = whole.slice(Math.max(0, pos - 6), pos);
      if ((pref === "じそく" && (before.includes("時速") || before.includes("じそく"))) ||
          (pref === "びょうそく" && (before.includes("秒速") || before.includes("びょうそく"))) ||
          (pref === "ふんそく" && (before.includes("分速") || before.includes("ふんそく")))) {
        return "";
      }
      return pref;
    }

    s = s.replace(SPEED_RANGE_RE, (_, n1Raw, n2, unit, offset, whole) => {
      const n1 = stripHyphenSign(whole, offset, n1Raw);
      const pref = speedPrefix(whole, offset, unit);
      const uRead = SPEED_UNITS[unit][1];
      return pref + decimal(n1) + uRead + "から" + decimal(n2) + uRead;
    });
    s = s.replace(SPEED_RE, (_, n1Raw, unit, offset, whole) => {
      const n1 = stripHyphenSign(whole, offset, n1Raw);
      return speedPrefix(whole, offset, unit) + decimal(n1) + SPEED_UNITS[unit][1];
    });

    s = s.replace(CURR_RANGE_RE, (_, sg1, sym1, n1, sc1, sg2, sym2, n2, sc2, offset, whole) => {
      if (sg1 === "-" && offset > 0 && isAlnumAscii(whole[offset - 1])) sg1 = "";
      return readMoney(sym1, sg1 + n1, sc1 || "") + "から" + readMoney(sym2 || sym1, sg2 + n2, sc2 || "");
    });
    s = s.replace(CURR_PREFIX_RE, (_, sg1, sym, sg2, num, sc, offset, whole) => {
      if (sg1 === "-" && offset > 0 && isAlnumAscii(whole[offset - 1])) sg1 = "";
      return readMoney(sym, (sg1 || sg2) + num, sc || "");
    });
    s = s.replace(CURR_SUFFIX_RE, (_, numRaw, sc, sym, offset, whole) => {
      return readMoney(sym, stripHyphenSign(whole, offset, numRaw), sc || "");
    });

    s = s.replace(PCT_RANGE_RE, (_, n1Raw, p1, n2, p2, offset, whole) => {
      return decimal(stripHyphenSign(whole, offset, n1Raw)) + pctWord(p1 || p2) + "から" + decimal(n2) + pctWord(p2);
    });
    s = s.replace(UNIT_RANGE_RE, (_, n1Raw, u1, n2, u2, offset, whole) => {
      return readUnitNumber(stripHyphenSign(whole, offset, n1Raw), u1 || u2) + "から" + readUnitNumber(n2, u2);
    });
    s = s.replace(COUNTER_RANGE_RE, (_, n1Raw, c1, n2, c2, offset, whole) => {
      return readCounter(stripHyphenSign(whole, offset, n1Raw), c1 || c2) + "から" + readCounter(n2, c2);
    });
    s = s.replace(NUM_TILDE_RANGE_RE, (_, n1Raw, n2, offset, whole) => {
      return decimal(stripHyphenSign(whole, offset, n1Raw)) + "から" + decimal(n2);
    });
    s = s.replace(NUM_HYPHEN_RANGE_RE, (_, n1, n2) => decimal(n1) + "から" + decimal(n2));
    s = s.replace(EQ_MINUS_RE, "マイナス");

    s = s.replace(KANJI_FRAC_RE, (_, d, n) => cardinal(d) + "ぶんの" + cardinal(n));
    s = s.replace(MIXED_FRAC_RE, (_, wRaw, n, d, offset, whole) => {
      return readFraction(n, d, stripHyphenSign(whole, offset, wRaw));
    });
    s = s.replace(FRAC_RE, (_, nRaw, d, offset, whole) => {
      return readFraction(stripHyphenSign(whole, offset, nRaw), d);
    });
    s = s.replace(RATIO_RE, (_, a, b) => readCounterInt(a, "たい", "T_GEM") + cardinal(b));

    s = s.replace(NO_REF_RE, (_, d) => {
      if (d.length > 1 && d[0] === "0") return "ナンバー" + readIdDigits(d);
      return "ナンバー" + cardinal(d);
    });
    s = s.replace(PAGE_REF_RE, (_, _p, num) => cardinal(num) + "ページ");
    s = s.replace(VOL_REF_RE, (_, num) => "ボリューム" + cardinal(num));
    s = s.replace(FIG_REF_RE, (_, num) => "ず" + cardinal(num));
    s = s.replace(ID_PREF_RE, (m, _k, digits) => {
      let prefix = m.slice(0, m.length - digits.length);
      prefix = prefix.replaceAll("ID", "アイディー").replaceAll("TEL", "でんわ").replaceAll("FAX", "ファックス");
      return prefix + readIdDigits(digits);
    });
    s = s.replace(CIRCLED_RE, (m) => "まる" + cardinal(CIRCLED[m]));

    s = s.replace(PCT_RE, (_, nRaw, tok, offset, whole) => {
      return decimal(stripHyphenSign(whole, offset, nRaw)) + pctWord(tok);
    });
    s = s.replace(AMP_UNIT_RE, (m, nRaw, offset, whole) => {
      if (hasContextBefore(whole, offset, AMP_CONTEXT, 16)) {
        return decimal(stripHyphenSign(whole, offset, nRaw)) + "アンペア";
      }
      return m;
    });
    s = s.replace(UNIT_RE, (_, nRaw, u, offset, whole) => {
      return readUnitNumber(stripHyphenSign(whole, offset, nRaw), u);
    });
    s = s.replace(DAI_NUM_COUNTER_RE, (_, num, ctr) => {
      return "だい" + (ctr ? readCounter(num, ctr) : cardinal(num));
    });
    s = s.replace(SCALE_COUNTER_RE, (_, nRaw, sc, ctr, offset, whole) => {
      return readScaleExpr(stripHyphenSign(whole, offset, nRaw), sc, ctr || "");
    });
    s = s.replace(NUM_COUNTER_RE, (_, nRaw, ctr, offset, whole) => {
      return readCounter(stripHyphenSign(whole, offset, nRaw), ctr);
    });
    s = s.replace(UNI_ROMAN_SEQ, (m) => {
      const v = romanValue(m);
      return v ? cardinal(String(v)) : "";
    });
    s = s.replace(BARE_NUM_RE, (_, nRaw, offset, whole) => {
      const raw = stripHyphenSign(whole, offset, nRaw);
      if (raw[0] !== "+" && raw[0] !== "-" && !raw.includes(".") && raw.length > 1 && raw[0] === "0") {
        return readIdDigits(raw);
      }
      return decimal(raw);
    });

    s = s.replace(ABBREV_RE, (_, g1) => ABBREVIATIONS[asciiLower(g1)]);
    s = s.replace(INITIALISM_RE, (m) => {
      const letters = asciiLower(m.replaceAll(".", ""));
      let out = "";
      for (let i = 0; i < letters.length; i++) {
        const name = LETTER_NAMES[letters[i]];
        if (name !== undefined) out += name;
      }
      return out;
    });
    s = s.replace(AMP_INIT_RE, (m) => m.split("&").map(readLatin).join("アンド"));
    if (HYPHEN_LEX_RE) s = s.replace(HYPHEN_LEX_RE, (_, g1) => LATIN_LEX[asciiLower(g1)]);
    s = s.replace(LATIN_WORD_RE, (m) => readLatin(m));

    s = s.replace(BRACKET_LABEL_RE, (_, g1) => g1 + "、");
    s = s.replace(ADJ_QUOTES_RE, "、");
    s = s.replace(QUOTES_RE, "");
    s = s.replace(PARENS_MID_RE, "、");
    s = s.replace(PARENS_END_RE, "、");
    s = s.replace(KANA_TILDE_RE, "ー");
    s = s.replace(KATA_DOT_RE, "");
    s = s.replace(PAUSE_RE, "、");
    s = s.replace(FINAL_SYM_RE, (m) => FINAL_SYM[m]);
    s = s.replace(NEWLINE_RE, (_, g1) => ("。？！、".includes(g1) ? g1 : g1 + "。"));
    s = s.replace(NON_OUTPUT_RE, "");
    return tidyPunctuation(s);
  }

  const api = { normalize };
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.TinyVocaJaNormalize = api;
})(globalThis);
