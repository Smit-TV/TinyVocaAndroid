"""Mathematics in the text of the languages other than English, in the words of each language: "x² + 3 ≤ 7" is
"икс в квадрате плюс 3 меньше или равно 7". What is a formula is told as in English (formulas.py); a dash, a slash or a star
in ordinary text stays as it was. The names of + = × ÷ ± are those of the symbols (assets/symbols, mostly CLDR)."""
from __future__ import annotations

import re

from . import formulas as en, greek

_KEYS = ("plus minus times divided equals less greater atmost atleast unequal about plusminus squared cubed power root cuberoot factorial "
         "absolute pi infinity sin cos tan ln log base lim integral sum").split()
# {} is the power, the base of a logarithm, or what stands between the bars; an empty field: no word, the sign is left as it is
_TABLE = """
ru|плюс|минус|умножить на|разделить на|равно|меньше|больше|меньше или равно|больше или равно|не равно|приблизительно равно|плюс-минус|в квадрате|в кубе|в степени {}|корень из|кубический корень из|факториал|модуль {}|пи|бесконечность|синус|косинус|тангенс|натуральный логарифм|логарифм|логарифм по основанию {}|предел|интеграл|сумма
be|плюс|мінус|памножыць на|падзяліць на|роўна|менш за|больш за|менш або роўна|больш або роўна|не роўна|прыблізна роўна|плюс-мінус|у квадраце|у кубе|у ступені {}|корань з|кубічны корань з|фактарыял|модуль {}|пі|бясконцасць|сінус|косінус|тангенс|натуральны лагарыфм|лагарыфм|лагарыфм па аснове {}|мяжа|інтэграл|сума
bg|плюс|минус|по|делено на|равно на|по-малко от|по-голямо от|по-малко или равно на|по-голямо или равно на|не е равно на|приблизително равно на|плюс минус|на квадрат|на куб|на степен {}|корен квадратен от|корен кубичен от|факториел|модул от {}|пи|безкрайност|синус|косинус|тангенс|натурален логаритъм от|логаритъм|логаритъм при основа {}|граница|интеграл|сума
sr|плус|минус|пута|подељено са|једнако|мање од|веће од|мање или једнако|веће или једнако|није једнако|приближно једнако|плус минус|на квадрат|на куб|на степен {}|корен из|кубни корен из|факторијел|апсолутна вредност {}|пи|бесконачно|синус|косинус|тангенс|природни логаритам|логаритам|логаритам са основом {}|лимес|интеграл|сума
kk|плюс|минус|көбейту|бөлу|тең|кіші|үлкен|кіші немесе тең|үлкен немесе тең|тең емес|шамамен тең|плюс-минус|квадраты|кубы|дәрежесі {}|квадрат түбір|куб түбір|факториал|модуль {}|пи|шексіздік|синус|косинус|тангенс|натурал логарифм|логарифм|логарифм негізі {}|шек|интеграл|қосынды
pl|plus|minus|razy|podzielić przez|równa się|jest mniejsze od|jest większe od|jest mniejsze lub równe|jest większe lub równe|nie równa się|równa się w przybliżeniu|plus minus|do kwadratu|do sześcianu|do potęgi {}|pierwiastek z|pierwiastek trzeciego stopnia z|silnia|wartość bezwzględna {}|pi|nieskończoność|sinus|kosinus|tangens|logarytm naturalny z|logarytm z|logarytm o podstawie {} z|granica|całka|suma
de|plus|minus|mal|geteilt durch|ist gleich|kleiner als|größer als|kleiner oder gleich|größer oder gleich|ungleich|ungefähr gleich|plus minus|zum Quadrat|hoch drei|hoch {}|Wurzel aus|dritte Wurzel aus|Fakultät|Betrag von {}|Pi|unendlich|Sinus|Kosinus|Tangens|natürlicher Logarithmus von|Logarithmus von|Logarithmus zur Basis {} von|Limes|Integral|Summe
nl|plus|min|keer|gedeeld door|is|kleiner dan|groter dan|kleiner dan of gelijk aan|groter dan of gelijk aan|is niet gelijk aan|is ongeveer gelijk aan|plusminus|kwadraat|tot de derde|tot de macht {}|wortel van|derdemachtswortel van|faculteit|absolute waarde van {}|pi|oneindig|sinus|cosinus|tangens|natuurlijke logaritme van|logaritme van|logaritme met grondtal {} van|limiet|integraal|som
da|plus|minus|gange|divideret med|er lig med|mindre end|større end|mindre end eller lig med|større end eller lig med|er ikke lig med|er cirka lig med|plus minus|i anden|i tredje|opløftet til {}|kvadratroden af|kubikroden af|fakultet|den absolutte værdi af {}|pi|uendelig|sinus|cosinus|tangens|den naturlige logaritme til|logaritmen til|logaritmen med grundtal {} til|grænseværdi|integral|sum
fr|plus|moins|fois|divisé par|égale|inférieur à|supérieur à|inférieur ou égal à|supérieur ou égal à|différent de|environ égal à|plus ou moins|au carré|au cube|puissance {}|racine carrée de|racine cubique de|factorielle|valeur absolue de {}|pi|l'infini|sinus|cosinus|tangente|logarithme népérien de|logarithme de|logarithme en base {} de|limite|intégrale|somme
es|más|menos|por|dividido por|igual a|menor que|mayor que|menor o igual que|mayor o igual que|distinto de|aproximadamente igual a|más menos|al cuadrado|al cubo|elevado a {}|raíz cuadrada de|raíz cúbica de|factorial|valor absoluto de {}|pi|infinito|seno de|coseno de|tangente de|logaritmo natural de|logaritmo de|logaritmo en base {} de|límite|integral|suma
pt|mais|menos|vezes|dividido por|igual a|menor que|maior que|menor ou igual a|maior ou igual a|diferente de|aproximadamente igual a|mais ou menos|ao quadrado|ao cubo|elevado a {}|raiz quadrada de|raiz cúbica de|fatorial|valor absoluto de {}|pi|infinito|seno de|cosseno de|tangente de|logaritmo natural de|logaritmo de|logaritmo na base {} de|limite|integral|soma
it|più|meno|per|diviso|uguale|minore di|maggiore di|minore o uguale a|maggiore o uguale a|diverso da|circa uguale a|più o meno|al quadrato|al cubo|alla {}|radice quadrata di|radice cubica di|fattoriale|valore assoluto di {}|pi greco|infinito|seno di|coseno di|tangente di|logaritmo naturale di|logaritmo di|logaritmo in base {} di|limite|integrale|somma
el|συν|μείον|επί|διά|ίσον|μικρότερο από|μεγαλύτερο από|μικρότερο ή ίσο με|μεγαλύτερο ή ίσο με|διάφορο του|περίπου ίσο με|συν πλην|στο τετράγωνο|στον κύβο|στη δύναμη {}|τετραγωνική ρίζα του|κυβική ρίζα του|παραγοντικό|απόλυτη τιμή του {}|πι|άπειρο|ημίτονο|συνημίτονο|εφαπτομένη|φυσικός λογάριθμος του|λογάριθμος του|λογάριθμος με βάση {} του|όριο|ολοκλήρωμα|άθροισμα
fi|plus|miinus|kertaa|jaettuna|on yhtä kuin|on pienempi kuin|on suurempi kuin|on pienempi tai yhtä suuri kuin|on suurempi tai yhtä suuri kuin|on eri suuri kuin|on noin|plus miinus|toiseen|kolmanteen|potenssiin {}|neliöjuuri|kuutiojuuri|kertoma|itseisarvo {}|pii|ääretön|sini|kosini|tangentti|luonnollinen logaritmi|logaritmi|{}-kantainen logaritmi|raja-arvo|integraali|summa
tr|artı|eksi|çarpı|bölü|eşittir|küçüktür|büyüktür|küçük eşittir|büyük eşittir|eşit değildir|yaklaşık olarak eşittir|artı eksi|kare|küp|üssü {}|karekök|küpkök|faktöriyel|mutlak değer {}|pi|sonsuz|sinüs|kosinüs|tanjant|doğal logaritma|logaritma|{} tabanında logaritma|limit|integral|toplam
uz|plyus|minus|karra|bo‘lingan|teng|kichik|katta|kichik yoki teng|katta yoki teng|teng emas|taxminan teng|plyus-minus|kvadrat|kub|daraja {}|kvadrat ildiz|kub ildiz|faktorial|modul {}|pi|cheksizlik|sinus|kosinus|tangens|natural logarifm|logarifm|{} asosli logarifm|limit|integral|yig‘indi
id|ditambah|dikurangi|kali|dibagi|sama dengan|kurang dari|lebih dari|kurang dari atau sama dengan|lebih dari atau sama dengan|tidak sama dengan|kira-kira sama dengan|plus minus|kuadrat|pangkat tiga|pangkat {}|akar kuadrat dari|akar pangkat tiga dari|faktorial|nilai mutlak dari {}|pi|tak hingga|sinus|kosinus|tangen|logaritma natural|logaritma|logaritma basis {}|limit|integral|jumlah
vi|cộng|trừ|nhân|chia|bằng|nhỏ hơn|lớn hơn|nhỏ hơn hoặc bằng|lớn hơn hoặc bằng|khác|xấp xỉ bằng|cộng trừ|bình phương|lập phương|mũ {}|căn bậc hai của|căn bậc ba của|giai thừa|giá trị tuyệt đối của {}|pi|vô cực|sin|cô sin|tang|lô ga tự nhiên của|lô ga|lô ga cơ số {} của|giới hạn|tích phân|tổng
sw|jumlisha|toa|mara|gawanya kwa|ni sawa na|ni ndogo kuliko|ni kubwa kuliko|ni ndogo kuliko au sawa na|ni kubwa kuliko au sawa na|si sawa na|ni takriban sawa na|jumlisha au toa|kipeo cha pili|kipeo cha tatu|kipeo cha {}|kipeo pili cha|kipeo tatu cha|factoria|thamani kamili ya {}|pai|usio na mwisho|saini|kosaini|tanjenti||logi|logi ya msingi {} ya||intigrali|jumla
mg|ampiana|ampihena|ampitomboina|zaraina|mitovy amin'ny|latsaky ny|mihoatra ny|latsaka na mitovy amin'ny|mihoatra na mitovy amin'ny|tsy mitovy amin'ny|eo ho eo amin'ny||toradroa|toratelo|miakatra {}|fakan'ny||||pi|tsy manam-petra|sinus|cosinus|tangente||logarithme||||
lg|gatta|ggyako|emirundi|gabanyamu|kyenkana|kitono ku|kinene ku|kitono oba kyenkana|kinene oba kyenkana|tekyenkana|||||||||||||||||||
ku|zêde|kêm|carî|parvekirî|wekhev|biçûktir e ji|mezintir e ji|biçûktir an wekhev|mezintir an wekhev|ne wekhev|nêzîkî|zêde an kêm|çargoşe|kup|hêza {}|koka çargoşe ya|||nirxa mutleq a {}|pî|bêdawî|sînus|kosînus|tanjant||logarîtma||||
ckb|کۆ|کەم|جاران|دابەش|یەکسانە بە|بچووکترە لە|گەورەترە لە|بچووکترە یان یەکسانە بە|گەورەترە یان یەکسانە بە|یەکسان نییە بە|نزیکەی|کۆ یان کەم|توان دوو|توان سێ|توان {}|ڕەگی دووجای|ڕەگی سێجای|||پای|بێکۆتایی|ساین|کۆساین|تانجێنت||لۆگاریتم||||
ar|زائد|ناقص|ضرب|على|يساوي|أصغر من|أكبر من|أصغر من أو يساوي|أكبر من أو يساوي|لا يساوي|يساوي تقريبا|زائد أو ناقص|تربيع|تكعيب|أس {}|الجذر التربيعي ل|الجذر التكعيبي ل|مضروب|القيمة المطلقة ل {}|باي|ما لا نهاية|جيب|جيب تمام|ظل|اللوغاريتم الطبيعي ل|لوغاريتم|لوغاريتم للأساس {} ل|نهاية|تكامل|مجموع
fa|به‌علاوه|منهای|ضربدر|تقسیم بر|مساوی|کوچکتر از|بزرگتر از|کوچکتر یا مساوی|بزرگتر یا مساوی|نامساوی|تقریبا مساوی|به‌علاوه منهای|به توان دو|به توان سه|به توان {}|رادیکال|ریشه سوم|فاکتوریل|قدر مطلق {}|پی|بی‌نهایت|سینوس|کسینوس|تانژانت|لگاریتم طبیعی|لگاریتم|لگاریتم در مبنای {}|حد|انتگرال|مجموع
ur|جمع|منفی|ضرب|تقسیم|برابر|سے کم|سے زیادہ|کم یا برابر|زیادہ یا برابر|برابر نہیں|تقریباً برابر|جمع یا منفی|کا مربع|کا مکعب|کی طاقت {}|جذر|جذر المکعب|فیکٹوریل|مطلق قدر {}|پائی|لامحدود|سائن|کوسائن|ٹینجنٹ|قدرتی لوگارتھم|لوگارتھم|لوگارتھم بنیاد {}|حد|انٹیگرل|مجموعہ
he|פלוס|מינוס|כפול|חלקי|שווה|קטן מ|גדול מ|קטן או שווה ל|גדול או שווה ל|לא שווה ל|שווה בערך ל|פלוס מינוס|בריבוע|בשלישית|בחזקת {}|שורש של|שורש שלישי של|עצרת|ערך מוחלט של {}|פאי|אינסוף|סינוס|קוסינוס|טנגנס|לוגריתם טבעי של|לוגריתם|לוגריתם לפי בסיס {} של|גבול|אינטגרל|סכום
hi|प्लस|माइनस|गुणा|भाग|बराबर|से छोटा|से बड़ा|से छोटा या बराबर|से बड़ा या बराबर|बराबर नहीं|लगभग बराबर|प्लस माइनस|का वर्ग|का घन|की घात {}|वर्गमूल|घनमूल|फ़ैक्टोरियल|निरपेक्ष मान {}|पाई|अनंत|साइन|कोसाइन|टैन्जेंट|प्राकृतिक लघुगणक|लघुगणक|आधार {} का लघुगणक|सीमा|समाकलन|योग
mr|अधिक|वजा|गुणिले|भागिले|बरोबर|पेक्षा लहान|पेक्षा मोठे|पेक्षा लहान किंवा बरोबर|पेक्षा मोठे किंवा बरोबर|बरोबर नाही|अंदाजे बरोबर|अधिक वजा|चा वर्ग|चा घन|चा घात {}|वर्गमूळ|घनमूळ|क्रमगुणित|निरपेक्ष किंमत {}|पाय|अनंत|साइन|कोसाइन|टॅन्जंट|नैसर्गिक लॉगरिदम|लॉगरिदम|पाया {} चा लॉगरिदम|मर्यादा|संकलन|बेरीज
sa|अधिकम्|ऊनम्|गुणितम्|भक्तम्|समम्|न्यूनम्|अधिकतरम्|न्यूनं समं वा|अधिकतरं समं वा|असमम्|प्रायः समम्||वर्गः|घनः|घातः {}|वर्गमूलम्|घनमूलम्||||अनन्तम्|||||||||
sd|प्लस|माइनस|गुणा|भाग|बराबर|||||||धन ऋण|||||||||||||||||
bn|যোগ|বিয়োগ|গুণ|ভাগ|সমান|এর চেয়ে ছোট|এর চেয়ে বড়|এর চেয়ে ছোট বা সমান|এর চেয়ে বড় বা সমান|সমান নয়|প্রায় সমান|যোগ বিয়োগ|এর বর্গ|এর ঘন|এর ঘাত {}|বর্গমূল|ঘনমূল|ফ্যাক্টরিয়াল|পরম মান {}|পাই|অসীম|সাইন|কোসাইন|ট্যানজেন্ট|স্বাভাবিক লগারিদম|লগারিদম|ভিত্তি {} লগারিদম|সীমা|সমাকলন|যোগফল
gu|વત્તા|ઓછા|ગુણ્યા|ભાગ્યા|બરાબર|થી નાનું|થી મોટું|થી નાનું અથવા બરાબર|થી મોટું અથવા બરાબર|બરાબર નથી|લગભગ બરાબર|વત્તા ઓછા|નો વર્ગ|નો ઘન|ની ઘાત {}|વર્ગમૂળ|ઘનમૂળ|ક્રમગુણિત|નિરપેક્ષ મૂલ્ય {}|પાઇ|અનંત|સાઇન|કોસાઇન|ટેન્જન્ટ|પ્રાકૃતિક લઘુગણક|લઘુગણક|આધાર {} નો લઘુગણક|સીમા|સંકલન|સરવાળો
pa|ਜੋੜ|ਘਟਾਓ|ਗੁਣਾ|ਭਾਗ|ਬਰਾਬਰ|ਤੋਂ ਛੋਟਾ|ਤੋਂ ਵੱਡਾ|ਤੋਂ ਛੋਟਾ ਜਾਂ ਬਰਾਬਰ|ਤੋਂ ਵੱਡਾ ਜਾਂ ਬਰਾਬਰ|ਬਰਾਬਰ ਨਹੀਂ|ਲਗਭਗ ਬਰਾਬਰ|ਜੋੜ ਘਟਾਓ|ਦਾ ਵਰਗ|ਦਾ ਘਣ|ਦੀ ਘਾਤ {}|ਵਰਗਮੂਲ|ਘਣਮੂਲ|||ਪਾਈ|ਅਨੰਤ|ਸਾਈਨ|ਕੋਸਾਈਨ|ਟੈਨਜੈਂਟ||ਲਘੂਗਣਕ||||
or|ଯୁକ୍ତ|ବିଯୁକ୍ତ|ଗୁଣନ|ଭାଗ|ସମାନ|ଠାରୁ ଛୋଟ|ଠାରୁ ବଡ଼|ଠାରୁ ଛୋଟ କିମ୍ବା ସମାନ|ଠାରୁ ବଡ଼ କିମ୍ବା ସମାନ|ସମାନ ନୁହେଁ|ପ୍ରାୟ ସମାନ|ଯୁକ୍ତ ବିଯୁକ୍ତ|ର ବର୍ଗ|ର ଘନ|ର ଘାତ {}|ବର୍ଗମୂଳ|ଘନମୂଳ|||ପାଇ|ଅସୀମ|||||||||
ta|கூட்டல்|கழித்தல்|பெருக்கல்|வகுத்தல்|சமம்|சிறியது|பெரியது|சிறியது அல்லது சமம்|பெரியது அல்லது சமம்|சமமில்லை|தோராயமாக சமம்|கூட்டல் கழித்தல்|வர்க்கம்|கனம்|அடுக்கு {}|வர்க்கமூலம்|கனமூலம்|காரணியம்|தனி மதிப்பு {}|பை|முடிவிலி|சைன்|கோசைன்|டேன்ஜென்ட்|இயல் மடக்கை|மடக்கை|அடிமானம் {} மடக்கை|எல்லை|தொகையீடு|கூட்டுத்தொகை
te|ప్లస్|మైనస్|ఇంటూ|భాగించు|సమానం|కంటే తక్కువ|కంటే ఎక్కువ|కంటే తక్కువ లేదా సమానం|కంటే ఎక్కువ లేదా సమానం|సమానం కాదు|దాదాపు సమానం|ప్లస్ మైనస్|వర్గం|ఘనం|ఘాతం {}|వర్గమూలం|ఘనమూలం|ఫ్యాక్టోరియల్|పరమ విలువ {}|పై|అనంతం|సైన్|కొసైన్|టాంజెంట్|సహజ సంవర్గమానం|సంవర్గమానం|ఆధారం {} సంవర్గమానం|అవధి|సమాకలనం|మొత్తం
kn|ಪ್ಲಸ್|ಮೈನಸ್|ಗುಣಿಸು|ಭಾಗಿಸು|ಸಮ|ಗಿಂತ ಕಡಿಮೆ|ಗಿಂತ ಹೆಚ್ಚು|ಗಿಂತ ಕಡಿಮೆ ಅಥವಾ ಸಮ|ಗಿಂತ ಹೆಚ್ಚು ಅಥವಾ ಸಮ|ಸಮವಲ್ಲ|ಸರಿಸುಮಾರು ಸಮ|ಪ್ಲಸ್ ಮೈನಸ್|ವರ್ಗ|ಘನ|ಘಾತ {}|ವರ್ಗಮೂಲ|ಘನಮೂಲ|ಕ್ರಮಗುಣಿತ|ನಿರಪೇಕ್ಷ ಮೌಲ್ಯ {}|ಪೈ|ಅನಂತ|ಸೈನ್|ಕೊಸೈನ್|ಟ್ಯಾಂಜೆಂಟ್||ಲಾಗರಿದಮ್||||
ml|പ്ലസ്|മൈനസ്|ഗുണം|ഹരണം|സമം|നേക്കാൾ ചെറുത്|നേക്കാൾ വലുത്|നേക്കാൾ ചെറുതോ തുല്യമോ|നേക്കാൾ വലുതോ തുല്യമോ|തുല്യമല്ല|ഏകദേശം തുല്യം|പ്ലസ് മൈനസ്|വർഗ്ഗം|ഘനം|കൃതി {}|വർഗ്ഗമൂലം|ഘനമൂലം|ഫാക്ടോറിയൽ|കേവലമൂല്യം {}|പൈ|അനന്തം|സൈൻ|കോസൈൻ|ടാൻജെന്റ്||ലോഗരിതം||||
si|ධන|ඍණ|වරක්|බෙදීම|සමාන|ට වඩා අඩු|ට වඩා වැඩි|ට වඩා අඩු හෝ සමාන|ට වඩා වැඩි හෝ සමාන|සමාන නොවේ|ආසන්න වශයෙන් සමාන|ධන ඍණ|වර්ගය|ඝනය|බලය {}|වර්ගමූලය|ඝනමූලය|||පයි|අනන්තය|සයින්|කොසයින්|ටැන්||ලඝුගණකය||||
mni|ꯄ꯭ꯂꯁ|ꯃꯥꯏꯅꯁ|ꯄꯨꯡꯕ|ꯌꯦꯟꯕ|ꯃꯥꯟꯅꯕ||||||ꯄ꯭ꯂꯁ ꯃꯥꯏꯅꯁ||||||||||||||||||
ne|जोड|घटाउ|गुणा|भाग|बराबर|भन्दा सानो|भन्दा ठूलो|भन्दा सानो वा बराबर|भन्दा ठूलो वा बराबर|बराबर होइन|लगभग बराबर|जोड वा घटाउ|को वर्ग|को घन|को घात {}|वर्गमूल|घनमूल|फ्याक्टोरियल|{} को निरपेक्ष मान|पाई|अनन्त|साइन|कोसाइन|ट्यान्जेन्ट|प्राकृतिक लगारिदम|लग|आधार {} को लग|सीमा|समाकलन|योगफल
th|บวก|ลบ|คูณ|หาร|เท่ากับ|น้อยกว่า|มากกว่า|น้อยกว่าหรือเท่ากับ|มากกว่าหรือเท่ากับ|ไม่เท่ากับ|ประมาณเท่ากับ|บวกหรือลบ|ยกกำลังสอง|ยกกำลังสาม|ยกกำลัง {}|รากที่สองของ|รากที่สามของ|แฟกทอเรียล|ค่าสัมบูรณ์ของ {}|พาย|อนันต์|ไซน์|โคไซน์|แทนเจนต์|ลอการิทึมธรรมชาติของ|ลอการิทึม|ลอการิทึมฐาน {} ของ|ลิมิต|ปริพันธ์|ผลรวม
zh|加|减|乘|除以|等于|小于|大于|小于等于|大于等于|不等于|约等于|正负|的平方|的立方|的{}次方|根号|三次根号|的阶乘|{}的绝对值|派|无穷大|正弦|余弦|正切|自然对数|对数|以{}为底的对数|极限|积分|求和
ja|プラス|マイナス|かける|わる|イコール|小なり|大なり|小なりイコール|大なりイコール|ノットイコール|ニアリーイコール|プラスマイナス|の2乗|の3乗|の{}乗|ルート|3乗根|の階乗|{}の絶対値|パイ|無限大|サイン|コサイン|タンジェント|自然対数|ログ|底{}のログ|リミット|積分|総和
ko|플러스|마이너스|곱하기|나누기|는|보다 작다|보다 크다|작거나 같다|크거나 같다|같지 않다|약|플러스마이너스|제곱|세제곱|의 {}제곱|루트|세제곱근|팩토리얼|절댓값 {}|파이|무한대|사인|코사인|탄젠트|자연로그|로그|밑이 {}인 로그|극한|적분|합
"""
WORDS = {line.split("|")[0]: dict(zip(_KEYS, line.split("|")[1:])) for line in _TABLE.strip().splitlines()}
for _of in WORDS.values():
    for _key in _KEYS:
        _of.setdefault(_key, "")

#: letters of formulas as each alphabet writes their names, for voices that leave a single Latin letter out or say it
#: as a sound or in English
LETTERS = {language: dict(zip("abcdefghijklmnopqrstuvwxyz", names.split())) for language, names in {
    "ar": "إيه بي سي دي إي إف جي إتش آي جيه كيه إل إم إن أو بي كيو آر إس تي يو في دبليو إكس واي زد",
    "fa": "اِی بی سی دی ای اِف جی اِچ آی جِی کِی اِل اِم اِن اُ پی کیو آر اِس تی یو وی دبلیو ایکس وای زِد",
    "he": "איי בי סי די אי אף ג'י אייץ' איי ג'יי קיי אל אם אן או פי קיו אר אס טי יו וי דאבליו אקס וואי זד",
    "hi": "ए बी सी डी ई एफ़ जी एच आई जे के एल एम एन ओ पी क्यू आर एस टी यू वी डब्ल्यू एक्स वाई ज़ेड",
    "ru": "а бэ цэ дэ е эф гэ аш и йот ка эль эм эн о пэ ку эр эс тэ у вэ дубль-вэ икс игрек зет",
    "be": "а бэ цэ дэ э эф гэ аш і ёт ка эль эм эн о пэ ку эр эс тэ у вэ дубль-вэ ікс ігрэк зэт",
    "bg": "а бе це де е еф ге ха и йот ка ел ем ен о пе ку ер ес те у ве дубъл-ве хикс игрек зет",
    "kk": "а бэ цэ дэ е эф гэ аш и йот ка эль эм эн о пэ ку эр эс тэ у вэ дубль-вэ икс игрек зет",
    "ur": "اے بی سی ڈی ای ایف جی ایچ آئی جے کے ایل ایم این او پی کیو آر ایس ٹی یو وی ڈبلیو ایکس وائی زیڈ",
    "sa": "ए बी सी डी ई एफ् जी एच् आइ जे के एल् एम् एन् ओ पी क्यू आर् एस् टी यू वी डब्ल्यू एक्स् वाइ जेड्",
}.items()}

_SIGNS = {"±": "plusminus", "×": "times", "÷": "divided", "≤": "atmost", "≥": "atleast", "≠": "unequal", "≈": "about", "π": "pi", "∞": "infinity",
          "√": "root", "∛": "cuberoot", "∫": "integral", "∑": "sum", "·": "times", "⋅": "times"}
_ANY = re.compile(r"[=+<>*/^|" + "".join(_SIGNS) + r"²³¹⁰⁴-⁹ⁿˣ−]|\d!|[-–]\s?\d|\d\s?-|(?:sin|cos|tan|log|ln)\b")
_RAISED = re.compile(r"(?:(?<=[\d)π])|(?<=(?<![^\W\d_π])[A-Za-z]))([⁺⁻]?[⁰¹²³⁴⁵⁶⁷⁸⁹ⁿˣ]+)")
_CYRILLIC_X = re.compile(r"(?:(?<=\d)|(?<=[-+−=*/(^<>≤≥√])|(?<=[-+−=*/^<>≤≥]\s)|^)[хХ](?=\s?[-+−=*/^²³)<>≤≥]|[.,;?!]?\s*$)", re.M)
_CYRILLIC_Y = re.compile(r"(?:(?<=\d)|(?<=[-+−=*/(^<>≤≥√])|(?<=[-+−=*/^<>≤≥]\s))[уУ](?=\s?[-+−=*/^²³)<>≤≥]|[.,;?!]?\s*$)", re.M)
_COMPARED = re.compile(r"(?<=[\w)²³π∞])\s?([<>])\s?(?=[-−]?[\w(√π∞])")
_GREEK = "[\u0370-\u03ff\u1f00-\u1fff]"
#: the number, not a letter of a Greek word such as "πατέρας", "π.χ." or the "πι" that was put in for it
_PI = f"(?<!{_GREEK})π(?!ι|{_GREEK}{{2}}|\\.{_GREEK})"
#: a dot right after a Greek word is the Greek semicolon
_ALWAYS = re.compile(rf"\s*([±×÷≤≥≠≈√∛∫∑]|(?<!{_GREEK}{{2}})[·⋅])\s*|({_PI}|∞)")
_FUNCTIONS = {"sin": "sin", "cos": "cos", "tan": "tan", "tg": "tan", "ln": "ln", "log": "log", "lg": "log", "lim": "lim"}
_FUNCTION = re.compile(r"(?<![^\W_])(sin|cos|tan|tg|ln|log|lg|lim)(?=\s?\(|\^|\s?\d|\s[a-zαβθφ](?![^\W_]))")
_NUMBERS = re.compile(r"(?<![\w.,/:-])\d+(?:[.,]\d+)?\s?[-+−*/]\s?\d+(?:[.,]\d+)?(?:\s?[-+−*/]\s?\d+(?:[.,]\d+)?)*\s?=")
_SINGLE = re.compile(r"(?<![^\W\d_])(?<![\w@.][-'’])[A-Za-z](?![^\W\d_]|[-'’@]\w)")
_UNIT_RATE = re.compile(r"[^\W\d_]{2,}\s?/")


def said(text: str, language: str) -> str:
    """`text` with its mathematics in the words of the language; unchanged where it has none."""
    words = WORDS.get(language)
    if not words or "://" in text:
        return text
    text, named = greek.hide(text, language)
    if not _ANY.search(text):
        return named(text) if named else text
    return "".join(_line(line, words, language, named or str) for line in text.splitlines(keepends=True))


def _line(line: str, words: dict[str, str], language: str, named) -> str:
    if not _ANY.search(line):
        return named(line)
    text = line
    if language in ("ru", "be", "bg", "sr", "kk"):  # the unknown is often typed with the Cyrillic letter
        changed = _CYRILLIC_Y.sub("y", _CYRILLIC_X.sub("x", text))
        if changed != text and re.search(r"[=+*/^²³<>≤≥]", text):
            text = changed

    def put(key, value=None):
        word = words[key]
        return None if not word else f" {word.format(value) if value is not None else word} "

    text = re.sub(r"(?<=[\w)\s])<=(?=[\w(\s-])", "≤", text)
    text = re.sub(r"(?<=[\w)\s])>=(?=[\w(\s-])", "≥", text)
    text = re.sub(r"(?<=[\w)] )!=(?= ?[\w(-])", "≠", text)
    text = _RAISED.sub(lambda m: f"^({m.group(1).translate(en._RAISED)})", text)
    formula = bool(en._UNKNOWN_TERM.search(text) or en._RELATION.search(text) or _NUMBERS.search(text) or re.search(r"[√∛∫∑≤≥≠≈]|\d!\s?=|=\s?\d*" + _PI, text))
    text = en._LOG.sub(lambda m: put("base", m.group(1)) or m.group(0), text)
    text = en._FACTORIAL.sub(lambda m: put("factorial") or m.group(0), text)
    if formula:
        text = en._ABSOLUTE.sub(lambda m: put("absolute", m.group(1)) or m.group(0), text)
        text = _COMPARED.sub(lambda m: put("less" if m.group(1) == "<" else "greater") or m.group(0), text)
    text = en._operators(text)
    for name, key in (("minus", "minus"), ("over", "divided"), ("divided by", "divided"), ("times", "times"), ("equals", "equals"), ("plus", "plus")):
        sign = {"minus": "-", "over": "/", "divided by": "/", "times": "*", "equals": "=", "plus": "+"}[name]
        text = text.replace(f"{en._PUT}{name} ", (words[key] or sign) + " ")
    if formula:  # beside a word that was put in
        text = re.sub(r"\s*(?<![=<>!+])([=+])(?![=+])\s*(?=[\w(√πφα-ω-])", lambda m: put("equals" if m.group(1) == "=" else "plus") or m.group(0), text)
        text = re.sub(r"(?:(?<=[\d)π²³])|(?<=(?<![^\W\d_])[A-Za-z]))\s[-−]\s(?=[\d(√πa-z](?![^\W\d_])|(?:sin|cos|tan|tg|ln|log)\b|√)", lambda m: put("minus") or m.group(0), text)
    text = _FUNCTION.sub(lambda m: put(_FUNCTIONS[m.group(1)]) or m.group(0), text)

    def power(match):
        value = (match.group("inside") or match.group("plain")).strip().replace("−", "-")
        key = {"2": "squared", "3": "cubed"}.get(value)
        value = re.sub(r"^-\s?", (words["minus"] or "-") + " ", re.sub(r"(?<=\d)(?=[a-z]$)", " ", value))
        return key and put(key) or put("power", value) or match.group(0)

    text = re.sub(_PI + r"\s?", lambda m: put("pi") or m.group(0), text) if formula else text
    text = en._POWER.sub(power, text)
    text = _ALWAYS.sub(lambda m: put(_SIGNS[m.group(1) or m.group(2)]) or m.group(0), text)
    if text == line and not en._UNKNOWN.search(text):
        return named(line)
    text = en._UNKNOWN.sub(r"\1 x", text)
    if formula:
        text = re.sub(r"(?<![\w.])(\d+(?:[.,]\d+)?)([a-z])(?![^\W_])", r"\1 \2", text)
    changed, text = text != line, named(text)
    names = LETTERS.get(language)
    if names and (formula or changed):
        text = _SINGLE.sub(lambda m: f" {names[m.group().lower()]} " if m.group().lower() in names else m.group(), text)
    end = text[len(text.rstrip("\r\n")):]
    return re.sub(r"[ \t]{2,}", " ", text.rstrip("\r\n")).strip() .replace(" ,", ",").replace(" .", ".") + end
