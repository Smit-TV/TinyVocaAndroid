"""Greek letters that stand alone in the text of another language ("sin α = 1", "TNF-α", "Δt") have a name there: альфа, alpha.
Without it a voice says them as a letter of its own alphabet, or not at all. π and Greek words are not touched."""
from __future__ import annotations

import re

_ORDER = "αβγδεζηθικλμνξορστυφχψω"
_SAME = {"ς": "σ", "ϑ": "θ", "ϕ": "φ", "ϵ": "ε", "ϱ": "ρ", "ϰ": "κ"}
_ALFA = "alfa beta gama delta epsilon zeta eta teta iota kapa lambda mu nu ksi omikron ro sigma tau upsilon fi ki psi omega"
_DEVANAGARI = "अल्फा बीटा गामा डेल्टा एप्सिलॉन जीटा ईटा थीटा आयोटा कप्पा लैम्डा म्यू न्यू ज़ाई ओमिक्रॉन रो सिग्मा टाउ अप्सिलॉन फाई काई साई ओमेगा"
_KURDISH = "ئەلفا بێتا گاما دێلتا ئێپسیلۆن زێتا ئێتا سێتا یۆتا کاپا لامدا میو نیو کسی ئۆمیکرۆن ڕۆ سیگما تاو یوپسیلۆن فای کای پسی ئۆمێگا"
NAMES = {language: dict(zip(_ORDER, names.split(",") if "," in names else names.split(), strict=True)) for language, names in {
    "en": "alpha beta gamma delta epsilon zeta eta theta iota kappa lambda mu nu xi omicron rho sigma tau upsilon phi chi psi omega",
    "de": "Alpha Beta Gamma Delta Epsilon Zeta Eta Theta Iota Kappa Lambda Mü Nü Xi Omikron Rho Sigma Tau Ypsilon Phi Chi Psi Omega",
    "fr": "alpha bêta gamma delta epsilon zêta êta thêta iota kappa lambda mu nu xi omicron rhô sigma tau upsilon phi khi psi oméga",
    "es": "alfa beta gamma delta épsilon zeta eta theta iota kappa lambda mi ni xi ómicron ro sigma tau ípsilon fi ji psi omega",
    "pt": "alfa beta gama delta épsilon zeta eta teta iota capa lambda mi ni csi ômicron rô sigma tau ípsilon fi qui psi ômega",
    "it": "alfa beta gamma delta epsilon zeta eta teta iota cappa lambda mi ni xi omicron ro sigma tau ipsilon fi chi psi omega",
    "nl": "alfa bèta gamma delta epsilon zèta èta thèta jota kappa lambda mu nu xi omikron rho sigma tau ypsilon phi chi psi omega",
    "da": "alfa beta gamma delta epsilon zeta eta theta iota kappa lambda my ny xi omikron rho sigma tau ypsilon fi chi psi omega",
    "pl": "alfa beta gamma delta epsilon dzeta eta teta jota kappa lambda mi ni ksi omikron ro sigma tau ipsylon fi chi psi omega",
    "fi": "alfa beeta gamma delta epsilon zeeta eeta theeta ioota kappa lambda myy nyy ksii omikron rhoo sigma tau ypsilon fii khii psii oomega",
    "tr": "alfa beta gama delta epsilon zeta eta teta iota kapa lamda mü nü ksi omikron ro sigma tau upsilon fi ki psi omega",
    "uz": _ALFA, "id": _ALFA, "sw": _ALFA, "mg": _ALFA, "lg": _ALFA,
    "vi": "an pha,bê ta,gam ma,đen ta,ép xi lon,dê ta,ê ta,thê ta,i ô ta,cáp pa,lam đa,muy,nuy,xi,ô mi crôn,rô,xích ma,tau,úp xi lon,phi,khi,psi,ô mê ga",
    "ru": "альфа бета гамма дельта эпсилон дзета эта тета йота каппа лямбда мю ню кси омикрон ро сигма тау ипсилон фи хи пси омега",
    "be": "альфа бэта гама дэльта эпсілон дзэта эта тэта ёта капа лямбда мю ню ксі амікрон ро сігма таў іпсілон фі хі псі амега",
    "bg": "алфа бета гама делта епсилон зета ета тета йота капа ламбда мю ню кси омикрон ро сигма тау ипсилон фи хи пси омега",
    "sr": "алфа бета гама делта епсилон зета ета тета јота капа ламбда ми ни кси омикрон ро сигма тау ипсилон фи хи пси омега",
    "kk": "альфа бета гамма дельта эпсилон дзета эта тета йота каппа лямбда мю ню кси омикрон ро сигма тау ипсилон фи хи пси омега",
    "ar": "ألفا بيتا غاما دلتا إبسيلون زيتا إيتا ثيتا أيوتا كابا لامدا ميو نيو كساي أوميكرون رو سيغما تاو أبسيلون فاي كاي بساي أوميغا",
    "fa": "آلفا بتا گاما دلتا اپسیلون زتا اتا تتا یوتا کاپا لاندا مو نو کسی اُمیکرون رو سیگما تاو اوپسیلون فی کی پسی اُمگا",
    "ur": "الفا بیٹا گاما ڈیلٹا ایپسیلون زیٹا ایٹا تھیٹا آئیوٹا کاپا لیمڈا میو نیو زائی اومیکرون رو سگما ٹاؤ اپسیلون فائی کائی سائی اومیگا",
    "ckb": _KURDISH, "ku": _KURDISH,
    "he": "אלפא ביתא גמא דלתא אפסילון זיתא איתא תטא יוטא קאפא למדא מיו ניו קסי אומיקרון רו סיגמא טאו אופסילון פי כי פסי אומגה",
    "hi": _DEVANAGARI, "mr": _DEVANAGARI.replace("ज़ाई", "झाय"), "sa": _DEVANAGARI.replace("ज़ाई", "क्साई").replace("ॉ", "ो"), "sd": _DEVANAGARI,
    "ne": "अल्फा बिटा गामा डेल्टा एप्सिलोन जिटा इटा थिटा आयोटा काप्पा ल्याम्डा म्यु न्यु जाई ओमिक्रोन रो सिग्मा टाउ अप्सिलोन फाई काई साई ओमेगा",
    "bn": "আলফা বিটা গামা ডেলটা এপসাইলন জিটা ইটা থিটা আয়োটা কাপ্পা ল্যামডা মিউ নিউ জাই ওমিক্রন রো সিগমা টাউ আপসাইলন ফাই কাই সাই ওমেগা",
    "gu": "આલ્ફા બીટા ગામા ડેલ્ટા એપ્સિલોન ઝીટા ઈટા થીટા આયોટા કપ્પા લેમ્ડા મ્યુ ન્યુ ઝાઈ ઓમિક્રોન રો સિગ્મા ટાઉ અપ્સિલોન ફાઈ કાઈ સાઈ ઓમેગા",
    "pa": "ਅਲਫ਼ਾ ਬੀਟਾ ਗਾਮਾ ਡੈਲਟਾ ਐਪਸੀਲੋਨ ਜ਼ੀਟਾ ਈਟਾ ਥੀਟਾ ਆਇਓਟਾ ਕੱਪਾ ਲੈਮਡਾ ਮਿਊ ਨਿਊ ਜ਼ਾਈ ਓਮੀਕਰੋਨ ਰੋ ਸਿਗਮਾ ਟਾਉ ਅਪਸੀਲੋਨ ਫਾਈ ਕਾਈ ਸਾਈ ਓਮੇਗਾ",
    "or": "ଆଲଫା ବିଟା ଗାମା ଡେଲଟା ଏପସିଲନ ଜିଟା ଇଟା ଥିଟା ଆୟୋଟା କାପା ଲାମଡା ମ୍ୟୁ ନ୍ୟୁ ଜାଇ ଓମିକ୍ରନ ରୋ ସିଗମା ଟାଉ ଅପସିଲନ ଫାଇ କାଇ ସାଇ ଓମେଗା",
    "ta": "ஆல்ஃபா பீட்டா காமா டெல்டா எப்சிலான் ஜீட்டா ஈட்டா தீட்டா அயோட்டா கப்பா லாம்டா மியூ நியூ சை ஓமிக்ரான் ரோ சிக்மா டாவ் உப்சிலான் ஃபை கை சை ஒமேகா",
    "te": "ఆల్ఫా బీటా గామా డెల్టా ఎప్సిలాన్ జీటా ఈటా తీటా అయోటా కప్పా లాంబ్డా మ్యూ న్యూ జై ఒమిక్రాన్ రో సిగ్మా టౌ అప్సిలాన్ ఫై కై సై ఒమేగా",
    "kn": "ಆಲ್ಫಾ ಬೀಟಾ ಗಾಮಾ ಡೆಲ್ಟಾ ಎಪ್ಸಿಲಾನ್ ಝೀಟಾ ಈಟಾ ಥೀಟಾ ಅಯೋಟಾ ಕಪ್ಪಾ ಲ್ಯಾಂಬ್ಡಾ ಮ್ಯೂ ನ್ಯೂ ಝೈ ಓಮಿಕ್ರಾನ್ ರೋ ಸಿಗ್ಮಾ ಟೌ ಅಪ್ಸಿಲಾನ್ ಫೈ ಕೈ ಸೈ ಒಮೆಗಾ",
    "ml": "ആൽഫ ബീറ്റ ഗാമ ഡെൽറ്റ എപ്സിലോൺ സീറ്റ ഈറ്റ തീറ്റ അയോട്ട കാപ്പ ലാംഡ മ്യൂ ന്യൂ സൈ ഒമിക്രോൺ റോ സിഗ്മ ടൗ അപ്സിലോൺ ഫൈ കൈ സൈ ഒമേഗ",
    "si": "ඇල්ෆා බීටා ගැමා ඩෙල්ටා එප්සිලෝන් සීටා ඊටා තීටා අයෝටා කප්පා ලැම්ඩා මියු නියු සයි ඔමික්‍රෝන් රෝ සිග්මා ටව් අප්සිලෝන් ෆයි කයි සයි ඔමේගා",
    "mni": "ꯑꯂꯐꯥ ꯕꯤꯇꯥ ꯒꯥꯃꯥ ꯗꯦꯂꯇꯥ ꯑꯦꯄꯁꯤꯂꯣꯟ ꯖꯤꯇꯥ ꯏꯇꯥ ꯊꯤꯇꯥ ꯑꯥꯌꯣꯇꯥ ꯀꯥꯄꯥ ꯂꯦꯝꯗꯥ ꯃꯤꯎ ꯅꯤꯎ ꯖꯥꯏ ꯑꯣꯃꯤꯀ꯭ꯔꯣꯟ ꯔꯣ ꯁꯤꯒꯃꯥ ꯇꯥꯎ ꯑꯄꯁꯤꯂꯣꯟ ꯐꯥꯏ ꯀꯥꯏ ꯁꯥꯏ ꯑꯣꯃꯦꯒꯥ",
    "th": "แอลฟา บีตา แกมมา เดลตา เอปไซลอน ซีตา อีตา ทีตา ไอโอตา แคปปา แลมบ์ดา มิว นิว ไซ โอไมครอน โร ซิกมา เทา อัปไซลอน ฟาย ไค พไซ โอเมกา",
    "zh": "阿尔法 贝塔 伽马 德尔塔 艾普西隆 泽塔 伊塔 西塔 约塔 卡帕 兰布达 缪 纽 克西 奥米克戎 柔 西格马 陶 宇普西隆 斐 希 普西 欧米伽",
    "ja": "アルファ ベータ ガンマ デルタ イプシロン ゼータ イータ シータ イオタ カッパ ラムダ ミュー ニュー クサイ オミクロン ロー シグマ タウ ウプシロン ファイ カイ プサイ オメガ",
    "ko": "알파 베타 감마 델타 엡실론 제타 에타 세타 요타 카파 람다 뮤 뉴 크사이 오미크론 로 시그마 타우 입실론 파이 카이 프사이 오메가",
}.items()}

#: ohm, kilo, mega, milli, micro: "5 kΩ", "5 μm". Most voices leave the Greek letter out, and 5 μm would be 5 m
UNITS = {language: words.split() for language, words in {
    "en": "ohm kilo mega milli micro", "de": "Ohm Kilo Mega Milli Mikro", "fr": "ohm kilo méga milli micro", "es": "ohmio kilo mega mili micro",
    "pt": "ohm quilo mega mili micro", "it": "ohm chilo mega milli micro", "nl": "ohm kilo mega milli micro", "da": "ohm kilo mega milli mikro",
    "pl": "om kilo mega mili mikro", "fi": "ohmi kilo mega milli mikro", "tr": "om kilo mega mili mikro", "uz": "om kilo mega milli mikro",
    "id": "ohm kilo mega mili mikro", "sw": "ohm kilo mega mili maikro", "mg": "ohm kilo mega mili mikro", "lg": "ohm kilo mega mili mikro",
    "vi": "ôm ki-lô mê-ga mi-li mi-crô", "ru": "ом кило мега милли микро", "be": "ом кіла мега мілі мікра", "bg": "ом кило мега мили микро",
    "sr": "ом кило мега мили микро", "kk": "ом кило мега милли микро", "ar": "أوم كيلو ميغا ميلي مايكرو", "fa": "اُهم کیلو مگا میلی میکرو",
    "ur": "اوہم کلو میگا ملی مائیکرو", "ckb": "ئۆم کیلۆ مێگا میلی مایکرۆ", "ku": "ئۆم کیلۆ مێگا میلی مایکرۆ", "he": "אוהם קילו מגה מילי מיקרו",
    "hi": "ओम किलो मेगा मिली माइक्रो", "mr": "ओम किलो मेगा मिली मायक्रो", "sa": "ओम किलो मेगा मिली माइक्रो", "sd": "ओम किलो मेगा मिली माइक्रो",
    "ne": "ओम किलो मेगा मिलि माइक्रो", "bn": "ওহম কিলো মেগা মিলি মাইক্রো", "gu": "ઓહ્મ કિલો મેગા મિલી માઇક્રો", "pa": "ਓਮ ਕਿਲੋ ਮੈਗਾ ਮਿਲੀ ਮਾਈਕ੍ਰੋ",
    "or": "ଓମ କିଲୋ ମେଗା ମିଲି ମାଇକ୍ରୋ", "ta": "ஓம் கிலோ மெகா மில்லி மைக்ரோ", "te": "ఓం కిలో మెగా మిల్లీ మైక్రో", "kn": "ಓಮ್ ಕಿಲೋ ಮೆಗಾ ಮಿಲಿ ಮೈಕ್ರೋ",
    "ml": "ഓം കിലോ മെഗാ മില്ലി മൈക്രോ", "si": "ඕම් කිලෝ මෙගා මිලි මයික්‍රෝ", "mni": "ꯑꯣꯝ ꯀꯤꯂꯣ ꯃꯦꯒꯥ ꯃꯤꯂꯤ ꯃꯥꯏꯀ꯭ꯔꯣ", "th": "โอห์ม กิโล เมกะ มิลลิ ไมโคร",
    "zh": "欧姆 千 兆 毫 微", "ja": "オーム キロ メガ ミリ マイクロ", "ko": "옴 킬로 메가 밀리 마이크로",
}.items()}
_OHM = re.compile(r"(?:(?<=\d)(\s?)|(?<!\w)(?=[kKMm\u03bc\u00b5]|\u2126))([kKMm\u03bc\u00b5]?)[\u03a9\u2126](?!\w)")
_MICRO = re.compile(r"(?<=\d)(\s?)[\u03bc\u00b5](?=(?:mol|Pa|Hz|Sv|Gy|[msgAVWFHLlJCTN])(?![^\W\d_\u00b2\u00b3]))")

#: "μm" whose number is read by another voice
_MICRO_FIRST = re.compile(r"^\s*[\u03bc\u00b5](mol|Pa|Hz|Sv|Gy|[msgAVWFHLlJCTN])(?![^\W\d_\u00b2\u00b3])")
_ENGLISH = {"m": "meters", "s": "seconds", "g": "grams", "l": "liters", "L": "liters"}

_GREEK = "\u0370-\u03ff\u1f00-\u1fff"
_LETTER = "[^\\W\\d_\u00b2\u00b3\u00b9\u2070-\u209c]"  # a raised digit is no letter
#: alone, or before one Latin letter ("Δt", but not "μm"); "5 Ω" is a unit
_ALONE = re.compile(rf"(?<!{_LETTER})(?:(?!(?<=\d)Ω|(?<=\d\s)Ω)([Α-ΟΡ-Ωα-ορ-ωϑϕϵϱϰ])(?!{_LETTER})|([ΓΔΘΛΣΦΨΩαβγδεζηθκλρστφχψω])(?=[A-Za-z](?!{_LETTER})))")
_WORD = re.compile(f"[{_GREEK}]{{2}}")
_STANDS = "zyqjbpvc"  # "z" and "y" first: they are taken for unknowns ("2z + 3" is a formula, "2q + 3" is not)


def hide(text: str, language: str):
    """`text` with other letters in place of the Greek ones, so that a formula with them is one like any other, and the function that puts
    the names there. (text, None): there are none to name."""
    if language in UNITS:
        ohm, *parts = UNITS[language]

        def resistance(match):
            word = parts["kMm\u03bc".index(match[2].replace("K", "k").replace("\u00b5", "\u03bc"))] if match[2] else ""
            many = "s" if language == "en" and not re.search(r"(?<![\d.,])1\s?$", text[:match.start(2)]) else ""
            return (" " if match[1] is not None else "") + (word + " " if word else "") + ohm + many  # in one word the voices swallow the end of it

        text = _OHM.sub(resistance, text)
        text = _MICRO_FIRST.sub(lambda m: f"{parts[3]} " + (_ENGLISH.get(m[1], m[1]) if language == "en" else m[1]), text)
        if language != "en":  # its own rules know "5 μm"
            text = _MICRO.sub(f" {parts[3]} ", text)
    names = NAMES.get(language)
    if not names or not _ALONE.search(text) or _WORD.search(text):
        return text, None
    taken = {c.lower() for c in re.findall(rf"(?<!{_LETTER}{{3}})[A-Za-z](?!{_LETTER}{{3}})", text)}
    free, given = [c for c in _STANDS if c not in taken], {}

    def put(match):
        letter = (match[1] or match[2]).lower()
        name = names[_SAME.get(letter, letter)]
        if name not in given and free:
            given[name] = free.pop(0)
        return given.get(name, f" {name}") + (" " if match[2] else "")

    text = _ALONE.sub(put, text)
    back = {letter: name for name, letter in given.items()}
    if not back:
        return text, lambda said: said
    stands = re.compile(rf"(?<!{_LETTER})[{''.join(back)}](?!{_LETTER})(?=(\d)?)")
    after_digit = re.compile(rf"(?<=\d)(?=[{''.join(back)}](?!{_LETTER}))")
    return text, lambda said: stands.sub(lambda m: back[m[0]] + (" " if m[1] is not None else ""), after_digit.sub(" ", said))
