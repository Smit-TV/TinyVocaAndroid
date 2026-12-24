"""The names of common signs as people say them, over those of Unicode CLDR in assets/symbols and assets/emoji: "C++" is
"C plus plus", not "C plus sign plus sign". make_names.py uses this too. Usage: spoken_symbols.py

"−" is the name of "-" before a number, and "․" (U+2024) that of "." inside a word or an address (TextRules.kt);
without them the names of "-" and "." are said there too."""
from pathlib import Path

ASSETS = Path(__file__).parents[1] / "app/src/main/assets"
SPOKEN = {
    "en": "+ plus|- dash|− minus|= equals|# hash|& and|@ at|< less than|> greater than|^ caret|_ underscore|` backtick|"
          "' apostrophe|․ dot|( left paren|) right paren|[ left bracket|] right bracket|{ left brace|} right brace|× times|÷ divided by|"
          "± plus minus|¬ not|№ number|† dagger|‡ double dagger|⁻ minus|™ trademark|« left angle quote|» right angle quote|"
          "← left arrow|→ right arrow|↑ up arrow|↓ down arrow",
    "ru": "- дефис|− минус|# решётка|@ собака|× умножить на|÷ разделить на|⁻ минус|' апостроф|← стрелка влево|→ стрелка вправо|↑ стрелка вверх|↓ стрелка вниз|© копирайт",
    "be": "- злучок|− мінус|# рашотка|× памножыць на|÷ падзяліць на|⁻ мінус|' апостраф|© аўтарскае права|® зарэгістравана|« левае двукоссе|» правае двукоссе|"
          "– кароткі працяжнік|— працяжнік",
    "kk": "+ плюс|- дефис|− минус|# тор|@ айқұлақ|× көбейту|÷ бөлу|⁻ минус|' апостроф|© авторлық құқық",
    "de": "+ Plus|- Bindestrich|− Minus|= gleich|# Raute|& und|@ at|× mal|÷ geteilt durch|± plus minus|⁻ minus|' Apostroph|° Grad|"
          "← Pfeil nach links|→ Pfeil nach rechts|↑ Pfeil nach oben|↓ Pfeil nach unten",
    "fr": "+ plus|- tiret|− moins|# dièse|& et|_ tiret bas|× fois|÷ divisé par|⁻ moins|' apostrophe|= égale|^ circonflexe|© copyright",
    "es": "+ más|- guion|− menos|& y|× por|÷ dividido por|± más menos|⁻ menos|' apóstrofo|% por ciento|^ circunflejo|§ sección|™ marca comercial",
    "it": "+ più|- trattino|− meno|# cancelletto|@ chiocciola|* asterisco|% per cento|$ dollaro|£ sterlina|° gradi|× per|÷ diviso|"
          "⁻ meno|' apostrofo|^ circonflesso|§ sezione|€ euro|¥ yen",
    "pt": "+ mais|- hífen|− menos|& e|. ponto|× vezes|÷ dividido por|⁻ menos|' apóstrofo|% por cento|^ circunflexo|© copyright|® registrado|™ marca registrada",
    "nl": "+ plus|- streepje|− min|= is gelijk aan|& en|< kleiner dan|> groter dan|/ slash|× keer|÷ gedeeld door|⁻ min|' apostrof|° graden|™ handelsmerk",
    "pl": "- łącznik|− minus|= równa się|@ małpa|_ podkreślenie|× razy|÷ podzielić przez|⁻ minus|' apostrof",
    "el": "+ συν|- παύλα|− μείον|# δίεση|& και|× επί|÷ διά|⁻ μείον|' απόστροφος|^ σιρκουμφλέξ",
    "tr": "+ artı|- tire|− eksi|# kare|& ve|× çarpı|÷ bölü|~ tilde|⁻ eksi|' kesme işareti|^ şapka",
    "uz": "+ plyus|- chiziqcha|− minus|# panjara|@ at|× karra|÷ bo‘linadi|⁻ minus|' apostrof|^ sirkumfleks|& va|€ yevro",
    "vi": "+ cộng|- gạch ngang|− trừ|= bằng|# thăng|& và|* sao|/ gạch chéo|\\ gạch chéo ngược|. chấm|, phẩy|: hai chấm|_ gạch dưới|"
          "< nhỏ hơn|> lớn hơn|× nhân|÷ chia|± cộng trừ|⁻ trừ|~ ngã|^ mũ|' nháy đơn|\" ngoặc kép|( mở ngoặc|) đóng ngoặc|[ mở ngoặc vuông|] đóng ngoặc vuông|{ mở ngoặc nhọn|} đóng ngoặc nhọn|"
          "; chấm phẩy|? chấm hỏi|! chấm than|… ba chấm",
    "sw": "+ jumlisha|- kistari|− kutoa|= sawa na|# reli|& na|@ kwa|. nukta|× mara|÷ gawanya kwa|⁻ kutoa|' apostrofi",
    "ar": "+ زائد|- واصلة|− ناقص|= يساوي|# هاشتاج|@ آت|× ضرب|÷ على|⁻ ناقص|' فاصلة علوية|& و|© حقوق نشر|™ علامة تجارية",
    "fa": "+ به‌علاوه|- خط تیره|− منها|# هشتگ|@ اَت|* ستاره|/ اسلش|× ضربدر|÷ تقسیم بر|⁻ منها|' آپاستروف|& و",
    "he": "+ פלוס|- מקף|− מינוס|< קטן מ|> גדול מ|× כפול|÷ חלקי|⁻ מינוס|' גרש|\\ לוכסן הפוך|@ שטרודל",
    "ur": "+ پلس|- ہائفن|− مائنس|= برابر|# ہیش|@ ایٹ|. ڈاٹ|_ انڈر اسکور|× ضرب|÷ تقسیم|⁻ مائنس|' اپوسٹروفی|& اور",
    "hi": "+ प्लस|- हाइफ़न|− माइनस|# हैश|& और|@ ऐट|․ डॉट|_ अंडरस्कोर|× गुणा|÷ भाग|⁻ माइनस|' अपॉस्ट्रॉफ़ी|® पंजीकृत|™ ट्रेड मार्क",
    "gu": "+ પ્લસ|- હાઇફન|− માઇનસ|# હેશ|& અને|@ એટ|․ ડોટ|_ અંડરસ્કોર|< નાનું|> મોટું|× ગુણ્યા|÷ ભાગ્યા|⁻ માઇનસ|' એપોસ્ટ્રૉફી|© કૉપિરાઇટ|™ ટ્રેડ માર્ક",
    "te": "+ ప్లస్|- హైఫన్|− మైనస్|# హ్యాష్|& మరియు|@ ఎట్|․ డాట్|_ అండర్‌స్కోర్|× ఇంటూ|÷ భాగించు|⁻ మైనస్|' అపాస్ట్రఫీ|* స్టార్|© కాపీరైట్|™ ట్రేడ్ మార్క్",
    "bn": "+ প্লাস|- হাইফেন|− মাইনাস|= সমান|# হ্যাশ|& এবং|@ অ্যাট|․ ডট|_ আন্ডারস্কোর|* তারকা চিহ্ন|< ছোট|> বড়|× গুণ|÷ ভাগ|± প্লাস মাইনাস|⁻ মাইনাস|' অ্যাপোস্ট্রফি|"
          ") প্রথম বন্ধনী শেষ|{ দ্বিতীয় বন্ধনী শুরু|} দ্বিতীয় বন্ধনী শেষ|[ তৃতীয় বন্ধনী শুরু|] তৃতীয় বন্ধনী শেষ|! বিস্ময় চিহ্ন|: কোলন|; সেমিকোলন|\\ ব্যাকস্ল্যাশ|^ ক্যারেট|"
          "‰ প্রতি হাজার|₹ ভারতীয় রুপি|™ ট্রেডমার্ক",
    "sa": "! विस्मयचिह्नम्|# हैश्|$ डालर्|% प्रतिशतम्|& च|' लोपचिह्नम्|) कोष्ठकान्तः|* तारकचिह्नम्|+ अधिकम्|, अल्पविरामः|- योजकचिह्नम्|− ऋणम्|. बिन्दुः|․ बिन्दुः|"
          "/ तिर्यग्रेखा|: द्विबिन्दुः|; अर्धविरामः|< न्यूनम्|= समम्|> अधिकतरम्|? प्रश्नचिह्नम्|@ ऐट्|[ चतुष्कोष्ठकारम्भः|] चतुष्कोष्ठकान्तः|\\ विपरीततिर्यग्रेखा|"
          "_ अधोरेखा|{ धनुःकोष्ठकारम्भः|} धनुःकोष्ठकान्तः|× गुणितम्|÷ भक्तम्|± अधिकं वा ऋणं वा|⁻ ऋणम्|° अंशः|– लघुरेखा|— दीर्घरेखा|‐ योजकचिह्नम्|… लोपबिन्दवः|"
          "“ उद्धरणारम्भः|” उद्धरणान्तः|₹ रूप्यकम्",
    "ml": "+ പ്ലസ്|- ഹൈഫൻ|− മൈനസ്|= സമം|# ഹാഷ്|& ആൻഡ്|@ അറ്റ്|․ ഡോട്ട്|, കോമ|! ആശ്ചര്യചിഹ്നം|_ അണ്ടർസ്കോർ|* നക്ഷത്രചിഹ്നം|< ചെറുത്|> വലുത്|× ഗുണം|÷ ഹരണം|"
          "± പ്ലസ് മൈനസ്|⁻ മൈനസ്|' അപ്പോസ്ട്രഫി|) ബ്രാക്കറ്റ് അവസാനം|[ ചതുര ബ്രാക്കറ്റ് ആരംഭം|] ചതുര ബ്രാക്കറ്റ് അവസാനം|} ചുരുണ്ട ബ്രാക്കറ്റ് അവസാനം|"
          "¡ തലകീഴായ ആശ്ചര്യചിഹ്നം|© പകർപ്പവകാശം|® രജിസ്റ്റേഡ്|^ സർകംഫ്ലക്സ്|′ പ്രൈം|″ ഇരട്ട പ്രൈം|‴ മൂന്ന് പ്രൈം",
    "si": "+ ධන|- හයිපන|− ඍණ|# හැෂ්|& සහ|@ ඇට්|. තිත|× වරක්|÷ බෙදීම|⁻ ඍණ|( විවෘත වරහන|\" උද්ධෘත|№ අංකය",
    "zh": "- 横杠|− 减|= 等于|# 井号|& 和|@ 艾特|․ 点|_ 下划线|× 乘|÷ 除以|+ 加|$ 美元|£ 英镑|⁻ 负|' 撇号|^ 脱字符|€ 欧元|¥ 元|§ 章节|₹ 卢比|₽ 卢布",
    "ja": "+ プラス|- ハイフン|− マイナス|= イコール|# シャープ|& アンド|@ アット|․ ドット|× かける|÷ わる|⁻ マイナス|' アポストロフィ|© コピーライト|® 登録商標|™ 商標",
    "ko": "+ 플러스|- 하이픈|− 마이너스|= 이퀄|# 샵|& 앤드|@ 앳|․ 점|$ 달러|£ 파운드|% 퍼센트|× 곱하기|÷ 나누기|⁻ 마이너스|' 아포스트로피",
}


def spoken(lang: str) -> dict:
    said = {part[0]: part[2:] for part in SPOKEN.get(lang, "").split("|") if part}
    if lang == "en":
        said["|"] = "vertical bar"  # the sign between the entries
    return said


def apply(lang: str) -> None:
    said = spoken(lang)
    file = ASSETS / f"symbols/{lang}.tsv"
    lines = [r for r in (line.split("\t") for line in file.read_text(encoding="utf-8").splitlines()) if r[0] not in "−․"]
    have = {r[0] for r in lines}
    lines = [[r[0], said.get(r[0], r[1]), *r[2:]] for r in lines]
    emoji = ASSETS / f"emoji/{lang}.tsv"
    names = [line.split("\t", 1) for line in emoji.read_text(encoding="utf-8").splitlines()]
    arrows = {r[0] for r in names} - have
    lines += [[sign, said[sign], "some" if sign == "−" else "all"] for sign in "−․" if sign in said]
    file.write_text("".join("\t".join(r) + "\n" for r in lines), encoding="utf-8")
    emoji.write_text("".join(f"{s}\t{said[s] if s in said and s in arrows else name}\n" for s, name in names), encoding="utf-8")
    missing = set(said) - have - arrows - set("−․")
    if missing:
        print(lang, "not in the tables:", missing)


if __name__ == "__main__":
    for file in sorted((ASSETS / "symbols").glob("*.tsv")):
        apply(file.stem)
