// Deterministic Standard Seoul Korean readings for the book-reader front end.
// Mirror of src/tiny_voca_vi/frontends/ko/normalize.py. Works in a classic
// Web Worker, the browser window, and Node. No runtime dependencies.
// Hanja table derived from masoris/hanja_hangul (CC0-1.0); see THIRD_PARTY_LICENSES.md.
(function (root) {
  "use strict";

  const MAX_INPUT = 100_000;
  const TABLES = {"letter_names":{"a":"에이","b":"비","c":"씨","d":"디","e":"이","f":"에프","g":"지","h":"에이치","i":"아이","j":"제이","k":"케이","l":"엘","m":"엠","n":"엔","o":"오","p":"피","q":"큐","r":"알","s":"에스","t":"티","u":"유","v":"브이","w":"더블유","x":"엑스","y":"와이","z":"제트"},"abbreviations":{"dr":"닥터","mr":"미스터","mrs":"미세스","ms":"미즈","prof":"프로페서","vs":"대","etc":"등","no":"넘버","vol":"권","fig":"그림","ch":"장","pp":"페이지","p":"페이지"},"latin_lexicalized":{"nasa":"나사","covid":"코로나","unesco":"유네스코","unicef":"유니세프","nato":"나토","asean":"아세안","apec":"에이펙","opec":"오펙","fifa":"피파","radar":"레이더","laser":"레이저","sonar":"소나","scuba":"스쿠바","wifi":"와이파이","wi-fi":"와이파이","bluetooth":"블루투스","internet":"인터넷","email":"이메일","e-mail":"이메일","web":"웹","app":"앱","blog":"블로그","youtube":"유튜브","google":"구글","apple":"애플","samsung":"삼성","naver":"네이버","kakao":"카카오","meta":"메타","amazon":"아마존","netflix":"넷플릭스","tesla":"테슬라","openai":"오픈에이아이","chatgpt":"챗지피티","python":"파이썬","java":"자바","javascript":"자바스크립트","linux":"리눅스","windows":"윈도우","android":"안드로이드","iphone":"아이폰","ipad":"아이패드","mac":"맥","seoul":"서울","korea":"코리아","busan":"부산","tokyo":"도쿄","paris":"파리","london":"런던","coffee":"커피","cafe":"카페","hotel":"호텔","taxi":"택시","bus":"버스","news":"뉴스","radio":"라디오","piano":"피아노","violin":"바이올린","guitar":"기타","camera":"카메라","computer":"컴퓨터","smartphone":"스마트폰","robot":"로봇","data":"데이터","system":"시스템","project":"프로젝트","team":"팀","game":"게임","music":"뮤직","movie":"무비","book":"북","test":"테스트","check":"체크","ok":"오케이","okay":"오케이","yes":"예스","hello":"헬로","sorry":"쏘리","thanks":"땡스","love":"러브","star":"스타","super":"슈퍼","smart":"스마트","global":"글로벌","digital":"디지털","online":"온라인","offline":"오프라인","service":"서비스","center":"센터","model":"모델","design":"디자인","brand":"브랜드","market":"마켓","energy":"에너지","studio":"스튜디오","festival":"페스티벌","classic":"클래식","jazz":"재즈","pop":"팝","rock":"록","drama":"드라마","comedy":"코미디","fantasy":"판타지","romance":"로맨스","science":"사이언스","fiction":"픽션","history":"히스토리","art":"아트","sports":"스포츠","golf":"골프","tennis":"테니스","soccer":"사커","marathon":"마라톤","olympic":"올림픽","vitamin":"비타민","protein":"프로틴","video":"비디오","audio":"오디오","media":"미디어","software":"소프트웨어","hardware":"하드웨어","network":"네트워크","server":"서버","cloud":"클라우드","code":"코드","file":"파일","link":"링크","site":"사이트","page":"페이지","menu":"메뉴","card":"카드","point":"포인트","bonus":"보너스","event":"이벤트","sale":"세일","free":"프리","open":"오픈","close":"클로즈","start":"스타트","stop":"스톱","top":"톱","best":"베스트","first":"퍼스트","new":"뉴","old":"올드","big":"빅","mini":"미니","pro":"프로","max":"맥스","plus":"플러스","minus":"마이너스","zero":"제로","one":"원","two":"투","three":"쓰리","k-pop":"케이 팝","e-book":"이북","vs":"대"},"currencies":{"₩":["원",""],"krw":["원",""],"$":["달러","센트"],"usd":["달러","센트"],"€":["유로","센트"],"eur":["유로","센트"],"£":["파운드","펜스"],"gbp":["파운드","펜스"],"¥":["엔",""],"jpy":["엔",""]},"speed_units":{"km/h":["시속","킬로미터"],"km/s":["초속","킬로미터"],"m/s":["초속","미터"],"m/min":["분속","미터"],"mph":["시속","마일"]},"units":{"km²":"제곱킬로미터","m²":"제곱미터","cm²":"제곱센티미터","mm²":"제곱밀리미터","m³":"세제곱미터","cm³":"세제곱센티미터","mm³":"세제곱밀리미터","km":"킬로미터","cm":"센티미터","mm":"밀리미터","μm":"마이크로미터","nm":"나노미터","m":"미터","mi":"마일","yd":"야드","ft":"피트","in":"인치","ha":"헥타르","kg":"킬로그램","mg":"밀리그램","μg":"마이크로그램","g":"그램","t":"톤","lbs":"파운드","lb":"파운드","oz":"온스","ml":"밀리리터","dl":"데시리터","l":"리터","cc":"씨씨","ms":"밀리초","sec":"초","min":"분","hrs":"시간","hr":"시간","tb":"테라바이트","gb":"기가바이트","mb":"메가바이트","kb":"킬로바이트","gbps":"기가비피에스","mbps":"메가비피에스","ghz":"기가헤르츠","mhz":"메가헤르츠","khz":"킬로헤르츠","hz":"헤르츠","kcal":"킬로칼로리","cal":"칼로리","kwh":"킬로와트시","kw":"킬로와트","mw":"메가와트","w":"와트","kv":"킬로볼트","v":"볼트","ma":"밀리암페어","a":"암페어","db":"데시벨","hpa":"헥토파스칼","ppm":"피피엠","rpm":"알피엠","fps":"에프피에스","px":"픽셀","p":"페이지"},"native_counters":["번째","시간","마리","그릇","켤레","자루","송이","그루","포기","조각","덩어리","덩이","가닥","마디","방울","봉지","상자","다발","묶음","모금","숟가락","바퀴","걸음","발짝","군데","가지","차례","세트","스푼","명","살","시","달","해","개","권","병","잔","대","채","벌","알","통","척","편","곡","줄","칸","겹","곳","밤","팀","쌍","짝","판","팩","캔","컵","배","놈","돌"],"sino_counters":["년대","개월","개국","개년","개소","개교","주년","학년","호선","번지","인분","주일","세기","퍼센트","프로","포인트","페이지","달러","센트","유로","파운드","페니","펜스","위안","루블","프랑","미터","센티미터","밀리미터","킬로미터","그램","킬로그램","밀리그램","리터","밀리리터","칼로리","킬로칼로리","헤르츠","바이트","킬로바이트","메가바이트","기가바이트","테라바이트","인치","피트","야드","마일","온스","노트","마하","데시벨","픽셀","화소","좌석","실점","득점","만원","억원","조원","만명","억명","년","월","일","주","초","박","원","엔","도","층","호","동","평","톤","위","등","급","반","조","항","부","절","화","회","차","기","세","인","강","막","점","골","타","승","패","무","석","표","건","종","할","푼","리","만","억","조"],"ambiguous_counters":["분","장","번","쪽"],"person_bun_prev":["손님","어른","어르신","선생님","선생","교수님","교수","박사님","박사","사장님","회장님","원장님","대표님","의원님","목사님","신부님","스님","고객님","고객","회원님","회원","내빈","귀빈","하객","부모님","할머니","할아버지","어머니","아버지","가족","일행","관계자","참석자","방문자","초대","모신","귀한","고마운","소중한","다른","그","이","저","어떤","모든","각","양","두","세","네","몇"],"person_bun_next":["오셨","오셔서","오시","오십","가셨","가시","계신","계셨","계시","계십","앉아","모셨","모시","말씀","인사","방문","참석","초대","함께","모두","모여","모이","남아","나가","들어오","들어갔","기다리"],"time_bun_next":["뒤","후","전","안","내","동안","간","만에","걸려","걸린","걸렸","걸리","남","지나","늦","빠르","정도","이상","이하","초","가량","남짓"],"sino_beon_prev":["기호","번호","선수","후보","타자","국도","지방도","출구","버스","노선"],"sino_beon_next":["출구","버스","노선","문제","문항","방","좌석","창구","승강장","게이트","트랙","홈","도로","국도","후보","선수","타자","보기","항목","선택지","질문","테이블","번지","타석","선","차선","코너"],"native_jjok_prev":["마늘","사과","배","수박","빵","피자","케이크","김","감","귤","오렌지"],"sino_jang_prev":["서장","본론","결론","부록","목차","부","편","권"],"ratio_prev":["비율","비","확률","스코어","점수","승부","경기","대결","배율","축척","화면","해상도","성비"],"id_prev":["전화","전화번호","연락처","문의","팩스","번호","비밀번호","우편번호","계좌","계좌번호","코드","호실"],"roman_prev":["챕터","파트","에피소드","시즌","시리즈","세계대전","대전","왕","여왕","황제","교황","국왕","엘리자베스","루이","헨리","찰스","조지","에드워드","필립","니콜라이","알렉산더","표트르","요한","바오로","베네딕토","프란치스코","레오","클레멘스","인노첸시오"],"native_ranges":{"1-2":"한두","2-3":"두세","3-4":"세네","4-5":"네다섯","5-6":"대여섯","6-7":"예닐곱","7-8":"일곱여덟","8-9":"여덟아홉"}};
  const HANJA_DATA = {"packed":"가伽佳假價加可呵哥嘉嫁家暇架枷柯歌珂痂稼苛茄街袈訶賈跏軻迦駕賈|각刻却各恪慤殼珏脚覺角閣|간侃刊墾奸姦干幹懇揀杆柬桿澗癎看磵稈竿簡肝艮艱諫間|갈乫喝曷渴碣竭葛蝎褐鞨喝褐喝|감勘坎堪嵌感憾戡敢柑橄減甘疳監瞰紺邯鑑鑒龕|갑匣岬甲胛鉀閘|강僵剛堈姜岡崗康強强彊慷江畺疆糠絳綱羌腔舡薑襁講鋼降鱇降襁|개个介价個凱塏愷愾慨改槪漑疥皆盖箇芥蓋鎧開慨|객喀客|갱坑粳羹|갹醵|거举倨去居巨拒据據擧渠炬祛距踞遽鉅鋸車|건乾件健巾建愆楗腱虔蹇鍵騫|걸乞傑杰桀|검儉劍劒檢瞼鈐黔|겁劫怯迲|게偈憩揭|격擊格檄激膈覡隔|견堅牽犬甄絹繭肩見譴遣鵑見|결抉決潔結缺訣|겸兼慊箝謙鉗鎌|경京俓倞倾傾儆勁勍卿坰境庚徑慶憬擎敬景暻更梗涇炅烱璟璥瓊痙硬磬竟競絅経經经耕耿脛莖警輕逕鏡頃頸驚鯨更|계係啓堺契季屆悸戒桂械棨溪界癸磎稽系繫繼計誡谿階鷄契|고古叩告呱固姑孤尻庫拷攷故敲暠枯槁沽痼皐睾稿羔考股膏苦苽菰藁蠱袴誥辜錮雇顧高鼓|곡哭斛曲梏穀谷鵠穀|곤困坤崑昆梱棍滾琨袞鯤|골汨骨|공供公共功孔工恐恭拱控攻珙空蚣貢鞏|과寡戈果瓜科菓誇課跨過鍋顆|곽槨藿郭|관串冠官寬慣棺款灌琯瓘管罐菅觀貫関關館串館|괄刮恝括适|광侊光匡壙廣曠洸炚狂珖矿礦筐胱鑛|괘卦掛罫|괴乖傀塊壞怪愧拐槐魁|굉宏紘肱轟|교乔交侨僑咬喬嬌嶠巧攪敎教校橋狡皎矯絞翹膠蕎蛟較轎郊餃驕鮫|구丘久九亀仇俱具勾区區口句咎嘔坵垢寇嶇廐懼拘救枸柩構歐毆毬求溝灸狗玖球瞿矩究絿耉臼舅舊苟衢謳購軀逑邱鉤銶駒驅鳩鷗龜龟句龜龜龜|국国國局菊鞠鞫麴|군君窘群裙軍郡|굴堀屈掘窟|궁宮弓穹窮芎躬|권倦券勸卷圈拳捲權淃眷|궐厥獗蕨蹶闕|궤机櫃潰詭軌饋|귀晷歸貴鬼|규叫圭奎揆槻珪硅窺竅糾葵規赳逵閨|균勻均畇筠菌鈞|귤橘|극克剋劇戟棘極隙|근僅劤勤懃斤根槿瑾筋芹菫覲謹谨近饉勤謹謹|금今妗擒昑檎琴禁禽芩衾衿襟金錦|급伋及急扱汲級給|긍亘兢矜肯|기企伎其冀嗜器圻基埼夔奇妓寄岐崎己幾忌技旗旣朞期杞棄棋機欺氣汽沂淇玘琦琪璂璣畸畿碁磯祁祇祈祺箕紀綺羈耆耭肌記譏豈起錡錤飢饑騎騏驥麒豈器祈冀|긴緊|길佶吉拮桔|김金|끽喫|나儺娜懦拿那|낙樂|난暖煖难難難難|날捏捺|남南枏楠湳男|납納衲|낭囊娘|내乃內内奈柰耐奈|녀女女|년年撚秊年撚秊|념念恬拈捻念捻|녕寗|노努奴弩瑙駑|농侬濃膿農|뇌惱腦|뇨尿尿|눈嫩|눌訥|뉴杻紐杻紐|능能|니你尼泥泥|닉匿溺匿溺|다多茶茶|단丹亶但單團坍壇彖斷旦檀段湍短端簞緞蛋袒鄲鍛丹|달撻澾獺疸達|담啖憺擔曇淡湛潭澹痰聃膽蕁覃談譚錟|답沓畓答踏遝|당唐堂塘幢当戇撞棠當糖螳黨糖|대代坮垈大對岱帶待戴擡玳臺袋貸隊黛戴|덕德悳|도倒刀到图圖堵塗導屠島嶋度徒悼挑掉搗桃棹櫂淘渡滔濤燾盜睹禱稻萄覩賭跳蹈逃途道都鍍陶韜度都|독毒瀆牘犢独獨督禿篤纛讀讀|돈墩惇敦旽暾沌焞燉豚頓|돌乭突突|동东仝冬凍動同憧東桐棟洞潼疼瞳童胴董銅洞|두兜斗杜枓痘竇荳豆逗頭|둔屯臀芚遁遯鈍|득得|등嶝橙燈登等藤謄鄧騰|라喇懶拏癩羅蘿螺裸邏喇懶癩羅蘿螺裸邏拏|락樂洛烙珞絡落諾酪駱洛烙珞落酪駱樂諾樂諾|란乱亂卵欄欒瀾爛蘭鸞亂卵欄爛蘭鸞|랄剌辣|람嵐擥攬欖濫籃纜藍襤覽嵐濫藍襤|랍拉臘蠟拉臘蠟|랑廊朗浪狼琅瑯螂郎郞廊朗浪狼郎郞朗|래來崍徠来萊來|랭冷冷|략掠略掠略|량两亮倆兩凉梁樑粮粱糧良諒輛量亮兩凉梁糧良諒量|려丽侣侶儷勵呂廬慮戾旅櫚濾礪藜蠣閭驢驪麗黎勵呂廬旅濾礪閭驪麗黎|력力曆歷瀝礫轢靂力曆歷轢|련憐戀攣漣煉璉練聯蓮輦連鍊憐戀漣煉璉練聯輦蓮連鍊練練|렬冽列劣洌烈裂列劣烈裂|렴廉斂殮濂簾廉殮簾|렵獵獵|령令伶囹寧岺嶺怜玲笭羚翎聆逞鈴零靈領齡寧令囹寧嶺怜玲羚聆鈴零靈領|례例澧禮醴隷隸例禮醴隸隷|로勞怒撈擄櫓潞瀘爐盧老蘆虜路輅露魯鷺鹵勞擄櫓爐盧老蘆虜路露魯鷺怒|록录碌祿綠绿菉錄鹿麓碌祿綠菉錄鹿|론論論|롱壟弄朧瀧瓏籠聾壟弄籠聾|뢰儡瀨牢磊賂賚賴雷牢磊賂雷|료了僚寮廖料燎療瞭聊蓼遼鬧了僚寮料燎療蓼遼|룡竜龍龙龍|루壘婁屢樓淚漏瘻累縷蔞褸鏤陋壘屢樓淚漏累縷陋|류劉旒柳榴流溜瀏琉瑠留瘤硫謬類劉柳流溜琉留硫類流|륙戮陸六戮陸|륜仑伦侖倫崙淪綸輪倫崙淪輪|률律慄栗率率律慄栗率|륭隆隆|륵勒肋勒肋|름凜凜|릉凌楞稜綾菱陵凌稜綾菱陵|리俐俚利厘吏唎履悧李梨浬犁狸理璃異痢籬罹羸莉裏裡里釐離鯉異利吏履李梨理痢罹裏裡里離|린吝潾燐璘藺躪隣鱗麟吝燐璘藺隣鱗麟|림林淋琳臨霖林淋臨|립砬立笠粒立笠粒|마摩瑪痲碼磨馬魔麻|막寞幕漠膜莫邈|만万卍娩巒彎慢挽晩曼滿漫灣瞞萬蔓蠻輓饅鰻|말唜抹末沫茉襪靺|망亡妄忘忙望網罔芒茫莽輞邙望|매买埋妹媒寐昧枚梅每煤罵買賣邁魅梅|맥脈貊陌驀麥|맹孟氓猛盟盲萌|멱冪覓|면免冕勉棉沔眄眠綿緬面麵免勉|멸滅蔑|명冥名命明暝椧溟皿瞑茗蓂螟酩銘鳴|몌袂|모侮冒募姆帽慕摸摹暮某模母毛牟牡瑁眸矛耗芼茅謀謨貌侮|목木沐牧目睦穆鶩|몰歿沒|몽夢朦蒙|묘卯墓妙廟描昴杳渺猫竗苗錨|무亩務巫憮懋戊拇撫无楙武毋無珷畝繆舞茂蕪誣貿霧鵡|묵墨默墨|문们們刎吻問文汶紊紋聞蚊門雯|물勿沕物|미味媚尾嵋彌微未梶楣渼湄眉米美薇謎迷靡黴|민岷悶愍憫敏旻旼民泯玟珉緡閔敏|밀密蜜謐|박剝博拍搏撲朴樸泊珀璞箔粕縛膊舶薄迫雹駁|반伴半反叛拌搬攀斑槃泮潘班畔瘢盤盼磐磻礬絆般蟠返頒飯磻飯|발勃发拔撥渤潑発發跋醱鉢髮魃|방倣傍坊妨尨幇彷房放方旁昉枋榜滂磅紡肪膀舫芳蒡蚌訪謗邦防龐|배俳倍培徘拜排杯湃焙盃背胚裴裵褙賠輩配陪|백伯佰帛柏栢白百魄|번幡樊煩燔番繁蕃藩飜繁|벌伐筏罰閥|범凡帆梵氾汎泛犯範范犯|법法琺|벽僻劈壁擘檗璧癖碧蘗闢霹|변卞变変弁變辨辯邊變|별別瞥鱉鼈|병丙並倂兵屛并幷昞昺柄棅炳甁病秉竝輧餠騈|보保堡報寶普步洑湺潽珤甫菩補褓譜輔|복伏僕匐卜宓復服福腹茯蔔複覆輹輻馥鰒復輻福覆|본本|볼乶|봉丰俸奉封峯峰捧棒烽熢琫縫蓬蜂逢鋒鳳|부仅付俯傅剖副否咐埠夫婦孚孵富府扶敷斧浮溥父符簿缶腐腑膚艀芙莩訃負賦賻赴趺部釜阜附駙鳧|북北北|분体分吩噴墳奔奮忿憤扮昐汾焚盆粉糞紛芬賁雰墳奔|불不佛弗彿拂不|붕崩朋棚硼繃鵬|비丕俾備匕匪卑妃婢庇悲憊扉批斐枇榧比毖毗毘沸泌琵痺砒碑秕秘粃緋翡肥脾臂菲蜚裨誹譬費鄙非飛鼻泌卑碑婢|빈嚬嬪彬斌檳殯浜濱瀕牝玭貧賓頻賓頻頻|빙冰憑氷聘騁|사乍事些仕伺似使俟傻僿史司唆嗣四士奢娑寫寺射巳師徙思捨斜斯柶査梭死沙泗渣瀉獅砂社祀祠私篩紗絲肆舍莎蓑蛇裟詐詞謝賜赦辭邪飼駟麝飼社|삭削朔|산产伞傘刪山散汕珊產産疝算蒜酸霰|살乷撒殺煞薩殺殺|삼三杉森渗芟蔘衫|삽揷澁鈒颯|상上丧伤偿傷像償商喪嘗孀尙峠常床庠廂想桑橡湘爽牀狀相祥箱翔裳觴詳象賞霜狀祥|새塞璽賽塞|색嗇穡索色索|생牲生甥笙|서书墅壻嶼序庶徐恕抒捿敍暑曙書栖棲犀瑞筮絮緖署胥舒薯西誓逝鋤黍鼠暑署|석夕奭席惜昔晳析汐淅潟石碩蓆釋錫|선仙僊先善嬋宣扇敾旋渲煽琁瑄璇璿癬禪線繕羨腺膳船蘚蟬詵跣選銑鐥饍鮮|설卨屑楔泄洩渫舌薛褻設說说雪齧說說|섬剡暹殲纖蟾贍閃陝|섭攝涉燮|성城声姓宬性惺成星晟猩珹盛省筬聖聲腥誠醒省盛|세世勢歲洗稅税笹細貰|소俏关召嘯塑宵小少巢所掃搔昭梳沼消溯瀟炤燒甦疎疏瘙笑篠簫素紹蔬蕭蘇訴逍遡邵銷韶騷|속俗屬束涑粟續謖贖速|손孫巽損蓀遜飡|송宋悚松淞訟誦送頌|쇄刷灑碎鎖|쇠衰釗|수修受嗽囚垂壽嫂守岫峀帥愁戍手授搜收數樹殊水洙漱燧狩獸琇璲瘦睡秀穗竪粹綏綬繡羞脩茱蒐蓚藪袖誰讐輸遂邃酬銖銹隋隧隨雖需須首髓鬚數搜輸|숙叔塾夙孰宿淑潚熟琡璹肅菽|순巡徇循恂旬栒楯橓殉洵淳珣盾瞬筍純脣舜荀蓴蕣詢諄醇錞順馴|술戌術述鉥|숭崇崧嵩|슬瑟膝蝨|습习拾濕習褶襲拾|승丞乘僧勝升承昇繩蠅陞僧|시侍匙嘶始媤尸屍屎市弑恃施是時枾柴猜矢示翅蒔蓍視試詩諡豕豺視視|식埴寔式息拭植殖湜熄篒蝕識軾食飾識|신伸侁信呻娠宸愼新晨燼申神紳腎臣莘薪藎蜃訊身辛迅神|실失实実室實悉|심審尋心沁深瀋甚芯諶|십什十什|쌍双雙|씨氏|아亚亞俄兒啞娥峨我牙芽莪蛾衙訝阿雅餓鴉鵝|악乐堊岳嶽幄惡愕握渥鄂鍔顎鰐齷惡|안安岸按晏案眼雁鞍顏顔颜鮟|알斡謁軋閼謁謁|암唵岩巖庵暗癌菴闇|압壓押狎鴨|앙仰央怏昻殃秧鴦|애厓哀埃崖愛曖涯碍艾隘靄|액厄扼掖液縊腋額|앵櫻罌鶯鸚|야也倻冶夜惹揶椰爺耶野|약弱約若葯蒻藥躍若|양佯壤孃恙揚攘敭暘楊樣洋瀁煬痒瘍禳穰羊襄讓釀陽養|어圄御於漁瘀禦語馭魚齬|억亿億憶抑檍臆|언偃堰彥彦焉言諺|얼孼蘖|엄严俺儼嚴奄广掩淹奄|업嶪業|엔円|여与予余如歟汝璵礖與艅茹輿轝餘|역亦域役易疫繹譯逆驛易|연嚥堧姸娟宴延挻捐椽沇沿涎涓淵演烟然煙燃燕研硏硯筵緣縯衍軟鉛鳶|열悅悦涅熱閱阅|염厭染炎焰琰艶苒閻髥鹽|엽曄燁葉葉|영塋嶸影映暎楹榮永泳渶潁濚瀛瀯煐營獰瑛瓔盈穎纓英詠迎鍈霙|예乂倪刈叡曳汭濊猊睿穢芮藝蘂裔詣譽豫銳锐霓預|오乌五伍俉傲午吳吾嗚塢墺奧娛寤悟懊敖旿晤梧汚澳烏熬獒筽蜈誤鰲鼇敖|옥屋沃獄玉鈺|온温溫瑥瘟穩縕蕴蘊瘟|올兀兀|옹壅擁瓮甕癰翁邕雍饔|와渦瓦窩窪臥蛙蝸訛|완婉完宛梡椀浣玩琓琬碗緩翫脘腕莞豌阮頑阮|왈曰|왕往旺枉汪王|왜倭娃歪矮|외外嵬巍猥畏|요僥凹堯夭妖姚寥嶢拗搖撓擾曜橈燿瑤窈窯繇繞耀腰蟯要謠遙邀饒|욕慾欲浴縟褥辱|용佣俑傭冗勇埇墉容庸慂榕涌湧溶熔瑢用甬聳茸蓉踊鎔鏞勇|우于优佑偶優又友右叹宇寓尤愚憂旴牛玗瑀盂祐禑禹紆羽芋藕虞迂遇郵釪隅雨雩羽祐|욱勖彧旭昱栯煜稶郁頊|운云橒殞澐熉耘芸蕓運隕雲韻|울亐蔚鬱|웅熊雄|원元原員園圓垣媛嫄寃怨愿援沅洹湲源爰猿瑗苑袁轅遠院願鴛|월月越鉞|위为伟伪位偉偽僞危圍委威尉慰暐渭爲瑋緯胃萎葦蔿蝟衛褘謂違韋魏|유乳侑儒兪唯喩孺宥幼幽庾悠惟愈愉揄攸有柔柚楡楢油洧游濡猶猷瑜由癒維臾萸裕誘諛諭踰蹂逾遊遺酉釉鍮愈揄諭|육六堉毓肉育|윤允奫尹潤玧胤贇鈗閏|율聿|융戎瀜絨融|은听垠恩慇殷誾銀隱|을乙|음吟淫蔭陰音飮|읍揖泣邑|응凝应應膺鷹|의义仪依倚儀宜意懿擬椅毅疑矣義艤薏蟻衣誼議醫|이二以伊夷姨已弛彛怡爾珥痍移而耳肄苡荑貳貽邇飴餌|익瀷益翊翌翼謚益益|인人仁刃印咽因姻寅引忍湮絪茵蚓認靭靷咽|일一佚佾壹日溢逸鎰馹逸逸|임临任壬妊姙恁稔荏賃|입入卄|잉仍剩孕芿|자仔刺咨姉姿子字孜恣慈滋炙煮玆瓷疵磁紫者自茨蔗藉諮資雌炙刺煮者滋煮者|작作勺嚼斫昨灼炸爵綽芍酌雀鵲勺爵|잔孱棧殘潺盞|잠岑暫潛箴簪蠶|잡杂雑雜|장丈仗匠場墻壯奬將帳庄張掌暲杖樟檣欌漿牆獐璋章粧腸臟臧莊葬蔣薔藏裝贓醬長障杖|재再哉在宰才材栽梓渽滓災縡裁財載齋齎|쟁争爭箏諍錚|저佇低储儲咀姐底抵杵楮樗沮渚狙猪疽箸紵苧菹著藷詛貯躇這邸雎齟猪渚著猪|적勣吊嫡寂摘敵滴狄的積笛籍績翟荻謫賊赤跡蹟迪迹適鏑|전专传佃佺傳全典前剪塡塼奠專展廛悛戰栓殿氈澱煎琠田电甸畑癲筌箋箭篆纏詮輾轉鈿銓錢鐫電顚顫餞全|절切截折浙癤竊節絶切節節|점占岾店漸点粘霑鮎點|접接摺蝶|정丁井亭侦停偵呈姃定幀庭廷征情挺政整旌晶晸柾楨檉正汀淀淨渟湞瀞炡玎珽町睛碇禎程穽精綎艇訂諪貞鄭酊釘鉦鋌錠霆靖靜頂鼎靖精禎瀞靖|제制劑啼堤帝弟悌提斉梯済濟祭第臍薺製諸蹄醍除際霽題齊齐諸諸|조俎兆凋助嘲弔彫措操早晁曹曺朝條棗槽漕潮照燥爪璪眺祖祚租稠窕粗糟組繰肇藻蚤詔調趙躁造遭釣阻雕鳥祖調|족族簇足鏃|존存尊|졸卒拙猝|종从倧宗從悰慫棕淙琮種終綜縱腫踪踵鍾鐘|좌佐坐左座挫|죄罪|주主住侏做周呪嗾奏姝宙州廚晝朱柱株注洲湊澍炷珠疇籌紂紬綢胄舟蛛註誅走躊輳週酎酒鑄駐|죽竹粥|준俊儁准埈寯峻晙樽浚準濬焌畯竣蠢逡遵雋駿|줄茁|중中仲众衆重|즉卽|즐櫛|즙楫汁葺|증增憎拯曾烝甑症繒蒸證贈憎贈憎贈|지之只咫地址志持指摯支旨智枝枳止池沚漬知砥祉祗紙肢脂至芝芷蜘誌贄趾遲祉遲|직直稙稷織職直|진唇嗔塵振搢晉晋桭榛殄津溱珍瑨璡畛疹盡眞真瞋秦縉縝臻蔯袗診賑軫辰進鎭陣陳震辰縉|질侄叱姪嫉帙桎瓆疾秩窒膣蛭質跌迭|짐斟朕|집執潗緝輯鏶集|징徵懲澄懲懲|차且侘借叉嗟嵯差次此磋箚蹉車遮|착捉搾着窄錯鑿齪着|찬撰澯燦璨瓚竄簒粲纂纘讚贊鑽餐饌|찰刹察擦札紮|참僭參塹慘慙懺斬站讒讖參|창仓倉倡創唱娼廠彰愴敞昌昶暢槍滄漲猖瘡窓脹艙菖蒼|채债債埰寀寨彩採砦綵菜蔡采釵彩|책冊柵策責|처凄処处妻悽處|척倜剔尺慽戚拓擲斥滌瘠脊蹠陟隻拓|천仟千喘天川擅泉淺玔穿舛薦賤踐遷釧闡阡韆|철凸哲喆徹撤澈綴輟轍鉄鐵铁|첨僉尖沾添甛瞻簽籤詹諂|첩堞妾帖捷牒疊睫諜貼輒|청厅廳晴淸聽菁請靑青鯖晴晴請|체剃替涕滯締諦逮遞體|초初剿哨憔抄招梢椒楚樵炒焦硝礁礎秒稍肖艸苕草蕉貂超酢醋醮|촉促囑燭矗蜀觸|촌寸忖村邨|총叢塚寵总悤憁摠総總聰蔥銃塚塚|촬撮|최催崔最|추墜抽推椎楸樞湫皺秋芻萩諏趨追鄒酋醜錐錘鎚雛騶鰍|축丑畜祝竺筑築縮蓄蹙蹴軸逐祝|춘春椿瑃|출出朮黜|충充忠沖蟲衝衷充|췌悴膵萃贅|취取吹嘴娶就炊翠聚脆臭趣醉驟鷲臭|측仄侧側厠惻測|층層層|치侈値值嗤峙幟恥梔歯治淄熾痔痴癡稚穉緇緻置致蚩輜雉馳齒齿|칙則勅飭|친亲親|칠七柒漆|침侵寢枕沈浸琛砧針鍼沈|칩蟄|칭秤稱|쾌快|타他咤唾墮妥惰打拖朶楕舵陀馱駝|탁倬卓啄坼托擢晫柝濁濯琢琸託鐸琢|탄呑嘆坦彈憚歎灘炭綻誕嘆|탈奪脫脱|탐探眈耽貪|탑塔搭榻|탕宕帑湯蕩|태兌台太怠態殆汰泰笞胎苔跆邰颱|택宅擇澤宅|탱撑|터攄|토兎吐土討|통慟桶痛筒統通|퇴堆槌腿褪退頹|투偷偸套妬投透鬪|특慝特|틈闖|파坡婆巴把播擺杷波派爬琶破罷芭跛頗|판判坂板版瓣販辦鈑阪|팔八叭捌|패佩唄悖敗沛浿牌狽稗覇貝|팽彭澎烹膨|퍅愎|편便偏扁片篇編翩遍鞭騙便|폄貶|평坪平枰萍評|폐吠嬖幣廢弊斃肺蔽閉陛|포佈包匍匏咆哺圃布怖抛抱捕泡浦疱砲胞脯苞葡蒲袍褒逋鋪飽鮑|폭幅暴曝瀑爆暴|표俵剽彪慓杓標漂瓢票表豹飄飇驃|품品稟|풍楓諷豊風馮|피彼披疲皮被避陂|필匹弼必珌畢疋筆苾馝|핍乏逼|하下何厦夏廈昰河瑕荷蝦賀遐霞鰕|학壑学學虐謔鶴鶴|한寒恨悍旱汉汗漢澣瀚罕翰閑閒限韓漢漢|할割轄|함函含咸啣喊檻涵緘艦銜陷鹹|합合哈盒蛤閤闔陜|항亢伉姮嫦巷恒抗杭桁沆港缸肛航項|해亥偕咳垓奚孩害懈楷海瀣蟹解該諧邂駭骸海|핵劾核|행倖幸杏荇行行|향乡享向响嚮珦鄕響餉饗香響響|허噓墟虛許|헌憲櫶獻軒|헐歇|험險驗|혁奕爀赫革|현俔峴弦懸晛泫炫玄玹現眩睍絃絢縣舷衒賢鉉顯|혈孑穴血頁|혐嫌|협侠俠協夾峽挾浹狹脅脇莢鋏頰|형亨兄刑型形泂滎瀅灐炯熒珩瑩荊螢衡逈邢鎣馨瑩|혜兮彗惠慧暳蕙蹊醯鞋|호乎互号呼壕壺好岵弧戶户扈昊晧毫浩淏湖滸澔濠濩灝狐琥瑚瓠皓祜糊縞胡芦葫蒿虎號蝴護豪鎬頀顥|혹惑或酷|혼婚昏混渾琿魂|홀忽惚笏|홍哄弘汞泓洪烘紅虹訌鴻|화伙化和嬅樺火畫畵禍禾花華話譁貨靴禍華|확廓扩擴攫確碻穫廓|환丸喚奐宦幻患換晥桓歡渙煥環紈還驩鰥|활活滑猾豁闊滑|황凰幌徨恍惶愰慌晃晄榥況湟滉潢煌璜皇篁簧荒蝗遑隍黃黄荒|회会匯回廻徊恢悔懷晦會檜淮澮灰獪繪膾茴蛔誨賄悔|획劃獲|횡宖橫鐄|효哮嚆孝效斅曉梟涍淆爻肴酵驍|후侯候厚后吼喉嗅帿後朽煦珝逅|훈勛勳塤壎暈焄熏燻薰訓暈|훙薨|훤喧暄煊萱|훼卉喙毁喙|휘彙徽揮暉煇諱輝麾|휴休携烋畦虧|휼恤譎鷸|흉兇凶匈洶胸|흑黑|흔昕欣炘痕|흘吃屹紇訖|흠欠欽歆|흡吸恰洽翕|흥興|희僖凞喜噫囍姬嬉希憘憙戱戲晞曦熙熹熺犧禧稀羲凞|힐詰","compounds":{"管絃樂團":"관현악단","交響樂團":"교향악단","室內樂團":"실내악단","管絃樂":"관현악","交響樂":"교향악","室內樂":"실내악","音樂家":"음악가","音樂會":"음악회","音樂堂":"음악당","音樂劇":"음악극","音樂":"음악","樂器":"악기","樂團":"악단","樂譜":"악보","樂章":"악장","樂曲":"악곡","樂隊":"악대","樂聖":"악성","國樂":"국악","洋樂":"양악","聲樂":"성악","器樂":"기악","雅樂":"아악","軍樂":"군악","奏樂":"주악","樂山":"요산","樂水":"요수","自轉車":"자전거","人力車":"인력거","停車場":"정거장","牛車":"우거","金氏":"김씨","金海":"김해","金浦":"김포","金泉":"김천","金堤":"김제","金九":"김구","金庾信":"김유신","金正喜":"김정희","金素月":"김소월","引率":"인솔","統率":"통솔","率直":"솔직","率先":"솔선","輕率":"경솔","綠茶":"녹차","紅茶":"홍차","抹茶":"말차","白茶":"백차","烏龍茶":"우롱차","難易度":"난이도","容易":"용이","安易":"안이","簡易":"간이","平易":"평이","難易":"난이","嫌惡":"혐오","憎惡":"증오","好惡":"호오","復活":"부활","復興":"부흥","降伏":"항복","投降":"투항","更年期":"갱년기","更新":"갱신","更生":"갱생","高麗參":"고려삼","人參":"인삼","紅參":"홍삼","山參":"산삼","水參":"수삼","一切":"일체","省略":"생략","洞察":"통찰","句讀":"구두","吏讀":"이두","敗北":"패배","相殺":"상쇄","減殺":"감쇄","遊說":"유세","龜裂":"균열","龜甲":"귀갑","六月":"유월","十月":"시월","困難":"곤란","承諾":"승낙","木果":"모과","十方":"시방"}};

  function toNullMap(obj) {
    const map = Object.create(null);
    for (const [k, v] of Object.entries(obj)) map[k] = v;
    return map;
  }

  const HANJA_MAP = Object.create(null);
  for (const chunk of HANJA_DATA.packed.split("|")) {
    const reading = chunk[0];
    for (let i = 1; i < chunk.length; i++) HANJA_MAP[chunk[i]] = reading;
  }
  const HANJA_COMPOUNDS = toNullMap(HANJA_DATA.compounds);
  let HANJA_MAX_COMPOUND = 1;
  for (const k of Object.keys(HANJA_COMPOUNDS)) {
    if (k.length > HANJA_MAX_COMPOUND) HANJA_MAX_COMPOUND = k.length;
  }

  const LETTER_NAMES = toNullMap(TABLES.letter_names);
  const ABBREVIATIONS = toNullMap(TABLES.abbreviations);
  const LATIN_LEX = toNullMap(TABLES.latin_lexicalized);
  const CURRENCIES = toNullMap(TABLES.currencies);
  const SPEED_UNITS = toNullMap(TABLES.speed_units);
  const UNITS = toNullMap(TABLES.units);
  const NATIVE_COUNTERS = new Set(TABLES.native_counters);
  const SINO_COUNTERS = new Set(TABLES.sino_counters);
  const AMBIGUOUS_COUNTERS = new Set(TABLES.ambiguous_counters);
  const ALL_COUNTERS = Array.from(
    new Set([...NATIVE_COUNTERS, ...SINO_COUNTERS, ...AMBIGUOUS_COUNTERS])
  ).sort((a, b) => (b.length - a.length) || (a < b ? -1 : a > b ? 1 : 0));

  const PERSON_BUN_PREV = new Set(TABLES.person_bun_prev);
  const PERSON_BUN_NEXT = TABLES.person_bun_next;
  const TIME_BUN_NEXT = TABLES.time_bun_next;
  const SINO_BEON_PREV = new Set(TABLES.sino_beon_prev);
  const SINO_BEON_NEXT = TABLES.sino_beon_next;
  const NATIVE_JJOK_PREV = new Set(TABLES.native_jjok_prev);
  const SINO_JANG_PREV = new Set(TABLES.sino_jang_prev);
  const RATIO_PREV = new Set(TABLES.ratio_prev);
  const ID_PREV = new Set(TABLES.id_prev);
  const ROMAN_PREV = new Set(TABLES.roman_prev);
  const NATIVE_RANGES = toNullMap(TABLES.native_ranges);

  const SINO_DIGIT = ["영", "일", "이", "삼", "사", "오", "육", "칠", "팔", "구"];
  const PHONE_DIGIT = ["공", "일", "이", "삼", "사", "오", "육", "칠", "팔", "구"];
  const SINO_SCALES = ["", "만", "억", "조", "경", "해"];
  const NATIVE_ONES = ["", "하나", "둘", "셋", "넷", "다섯", "여섯", "일곱", "여덟", "아홉"];
  const NATIVE_PRENOM = ["", "한", "두", "세", "네", "다섯", "여섯", "일곱", "여덟", "아홉"];
  const NATIVE_TENS = ["", "열", "스물", "서른", "마흔", "쉰", "예순", "일흔", "여든", "아흔"];
  const MONTHS = [
    "", "일월", "이월", "삼월", "사월", "오월", "유월",
    "칠월", "팔월", "구월", "시월", "십일월", "십이월",
  ];

  const COMPOUND_SCALE_COUNTERS = toNullMap({
    "만원": ["만", "원"],
    "억원": ["억", "원"],
    "조원": ["조", "원"],
    "만명": ["만", "명"],
    "억명": ["억", "명"],
  });

  const INLINE_SPACES = " \t\v\f\x85\xa0\u1680\u2000\u2001\u2002\u2003\u2004" +
    "\u2005\u2006\u2007\u2008\u2009\u200a\u202f\u205f\u3000\ufeff";
  const LINE_BREAKS = "\n\r\u2028\u2029";

  const FOLD = {
    a: "àáâãäåāăą", c: "çćĉċč", d: "ďđ", e: "èéêëēĕėęě", g: "ĝğġģ",
    h: "ĥħ", i: "ìíîïĩīĭį", j: "ĵ", k: "ķ", l: "ĺļľŀł", n: "ñńņň",
    o: "òóôõöøōŏő", r: "ŕŗř", s: "śŝşš", t: "ţťŧ", u: "ùúûüũūŭůűų",
    w: "ŵ", y: "ýÿŷ", z: "źżž",
  };
  const VULGAR = {
    "½": "1/2", "⅓": "1/3", "⅔": "2/3", "¼": "1/4", "¾": "3/4",
    "⅕": "1/5", "⅖": "2/5", "⅗": "3/5", "⅘": "4/5", "⅙": "1/6",
    "⅚": "5/6", "⅛": "1/8", "⅜": "3/8", "⅝": "5/8", "⅞": "7/8",
  };
  const UNICODE_ROMAN_VAL = toNullMap({
    "Ⅰ": 1, "Ⅱ": 2, "Ⅲ": 3, "Ⅳ": 4, "Ⅴ": 5, "Ⅵ": 6,
    "Ⅶ": 7, "Ⅷ": 8, "Ⅸ": 9, "Ⅹ": 10, "Ⅺ": 11, "Ⅻ": 12,
    "ⅰ": 1, "ⅱ": 2, "ⅲ": 3, "ⅳ": 4, "ⅴ": 5, "ⅵ": 6,
    "ⅶ": 7, "ⅷ": 8, "ⅸ": 9, "ⅹ": 10, "ⅺ": 11, "ⅻ": 12,
  });
  const UNIT_LIGATURES = {
    "℃": "°C", "℉": "°F", "㎢": "km²", "㎡": "m²", "㎠": "cm²", "㎟": "mm²",
    "㎥": "m³", "㎤": "cm³", "㎜": "mm", "㎝": "cm", "㎞": "km", "㎏": "kg",
    "㎎": "mg", "㎖": "mL", "ℓ": "L", "㎐": "Hz", "㎑": "kHz", "㎒": "MHz",
    "㎓": "GHz", "㎘": "kL", "㎍": "μg", "㎛": "μm", "㎚": "nm", "㎳": "ms",
    "㎉": "kcal", "㏈": "dB", "㍱": "hPa", "㏊": "ha",
  };

  const TRANSLATE = Object.create(null);
  for (const [plain, chars] of Object.entries(FOLD)) {
    for (const ch of chars) {
      TRANSLATE[ch] = plain;
      TRANSLATE[ch.toUpperCase()] = plain.toUpperCase();
    }
  }
  Object.assign(TRANSLATE, {
    "ß": "ss", "æ": "ae", "Æ": "AE", "œ": "oe", "Œ": "OE", "ð": "d", "Ð": "D", "þ": "th", "Þ": "Th",
    "，": ",", "。": ".", "．": ".", "？": "?", "！": "!", "；": ";", "：": ":",
    "％": "%", "＋": "+", "－": "-", "−": "-", "‐": "-", "‑": "-", "～": "~", "〜": "~",
    "／": "/", "⁄": "/", "（": "(", "）": ")", "［": "[", "］": "]", "｛": "{", "｝": "}",
    "￦": "₩", "＄": "$", "￥": "¥", "￡": "£", "＆": "&", "＠": "@", "＃": "#",
    "＝": "=", "×": "×", "÷": "÷",
  });
  for (const ch of INLINE_SPACES) TRANSLATE[ch] = " ";
  for (const ch of LINE_BREAKS) TRANSLATE[ch] = "\n";
  for (let i = 0; i < 10; i++) TRANSLATE[String.fromCharCode(0xFF10 + i)] = String(i);
  for (let i = 0; i < 26; i++) {
    TRANSLATE[String.fromCharCode(0xFF21 + i)] = String.fromCharCode(65 + i);
    TRANSLATE[String.fromCharCode(0xFF41 + i)] = String.fromCharCode(97 + i);
  }
  Object.assign(TRANSLATE, UNIT_LIGATURES);
  for (const [ch, ratio] of Object.entries(VULGAR)) TRANSLATE[ch] = " " + ratio;

  function escapeRegex(str) {
    return str.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  }

  const HEADING_LINE = /^(?:제 ?(?:[0-9]{1,4}|[IVXLCDM]{1,7}|[\u2160-\u217b]) ?(?:장|부|편|절|권|화|조|항|과|강|막|회)|(?:[0-9]{1,3}|[IVXLCDM]{1,7}|[\u2160-\u217b]|[가-하])\. ?.{1,36}|(?:프롤로그|에필로그|서문|머리말|목차|차례|부록|맺음말|후기|작가의 말))$/;
  const GLOSS_RE = /([가-힣]) ?\(([^()]{1,80})\)/g;
  const HANJA_RUN_RE = /[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]{1,100000}/g;
  const JOSA_RE = /^(?:짜리|어치|동안|정도|이상|이하|미만|초과|이내|이전|이후|가량|남짓|씩|쯤|간|째|전|후|뒤|안|밖|내|외|중|당|별|경|여)?(?:에서|에게서|에게|한테서|한테|께서|께|으로서|으로써|으로|로서|로써|로|까지|부터|마다|보다|처럼|같이|조차|마저|밖에|이나마|나마|이나|이야|이라서|이라고|이라는|이라면|이라도|이라|라서|라고|라는|라면|라도|라|이고|이며|이면|이지만|이지|이다|이었다|이었|였다|였|입니다|이십니다|이시다|이시|이신|이셨|이셔서|이세요|이에요|이어요|예요|이네|이요|이군|이구나|은|는|이|가|을|를|의|에|와|과|도|만|야|나|고|며|면|지만|지|다|네|요|군){0,3}$/;
  const STEM_JOSA_RE = /(?:에서는|에서도|에서만|에서|에게서|에게|한테서|한테|께서|께|으로는|으로도|으로|로는|로도|로|까지는|까지|부터는|부터|마다|보다|처럼|같이|조차|마저|밖에|이나|이야|이라|이고|이며|이다|은|는|이|가|을|를|의|에|와|과|도|만)$/;
  const ROMAN_VALID_RE = /^M{0,3}(?:CM|CD|D?C{0,3})(?:XC|XL|L?X{0,3})(?:IX|IV|V?I{0,3})$/;
  const ASCII_UPPER_RE = /^[A-Z]+$/;

  const INT = String.raw`(?:[0-9]{1,3}(?:,[0-9]{3}){1,8}|[0-9]{1,100000})`;
  const NUMBER = String.raw`(?:${INT}(?:\.[0-9]{1,30})?|\.[0-9]{1,30})`;
  const SIGNED = String.raw`[+-]?${NUMBER}`;
  const RANGE_SEP = String.raw`(?: ?[~–] ?|-(?![+-]))`;
  const SPEED_PAT = Object.keys(SPEED_UNITS).sort((a, b) => b.length - a.length).map(escapeRegex).join("|");
  const UNIT_PAT = Object.keys(UNITS).sort((a, b) => b.length - a.length).map(escapeRegex).join("|");
  const ABBREV_PAT = Object.keys(ABBREVIATIONS).sort((a, b) => b.length - a.length).map(escapeRegex).join("|");
  const DOMAIN_PREFIX = String.raw`(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.){1,6}`;
  const DOMAIN_END = String.raw`(?![a-z0-9_-])`;
  const DOMAIN = DOMAIN_PREFIX + "[a-z]{2,24}" + DOMAIN_END;
  const BARE_DOMAIN = DOMAIN_PREFIX + String.raw`(?:com|org|net|edu|gov|io|kr|co\.kr|or\.kr|go\.kr|ac\.kr)` + DOMAIN_END;
  const WEB_TAIL = String.raw`(?:[/?#][a-z0-9_~%./?&=+#:@-]{0,200}[a-z0-9_~%/#=+-]|/)?`;

  const RULES = [
    ["web", String.raw`[a-z0-9_+%-][a-z0-9_.+%-]{0,63}@${DOMAIN}|(?:https?://|www\.)${DOMAIN}${WEB_TAIL}|${BARE_DOMAIN}${WEB_TAIL}`],
    ["iso_date", String.raw`(?:1[0-9]{3}|2[0-9]{3})[-./](?:0?[1-9]|1[0-2])[-./](?:0?[1-9]|[12][0-9]|3[01])(?![0-9]|\.[0-9])`],
    ["phone", String.raw`(?:\+82[- ]?0?[0-9]{1,3}|0[0-9]{1,3})-[0-9]{3,4}-[0-9]{4}(?![0-9])|(?:15|16|18)[0-9]{2}-[0-9]{4}(?![0-9])`],
    ["je_roman", String.raw`제 ?(?:[IVXLCDM]{1,7}|[\u2160-\u217b])(?: ?(?:장|권|부|편|절|화|막|회|차|호|기|조|항|과|강|세|대|군|단))?(?![a-z])`],
    ["je_num", String.raw`제 ?[0-9]{1,6}(?: ?(?:번째|장|권|부|편|절|화|막|회|차|호|기|조|항|과|강|세|대|군|단))?(?![0-9])`],
    ["unicode_roman", String.raw`[\u2160-\u217b](?: ?(?:세|장|권|부|편|절|화|막|회|차|호|기|조|항))?`],
    ["roman_counter", String.raw`[IVXLCDM]{1,7} ?(?:세|장|권|부|편|절|화|막|회|차|호|기|조|항)(?![a-z])`],
    ["range_unit", String.raw`${SIGNED}${RANGE_SEP}${SIGNED} ?(?:${SPEED_PAT}|${UNIT_PAT}|°C|°F|°)(?![a-z0-9])`],
    ["range_percent", String.raw`${SIGNED}${RANGE_SEP}${SIGNED} ?%p?(?![a-z])`],
    ["range_hangul", String.raw`${INT}${RANGE_SEP}${INT}(?:[가-힣]{1,20}| (?!제 ?(?:[0-9]|[IVXLCDM]))[가-힣]{1,20})`],
    ["range_bare", String.raw`${NUMBER} ?[~–] ?${NUMBER}`],
    ["ampm_time", String.raw`(?:[ap](?:\.m\.?|m(?![a-z])) ?[0-9]{1,2}(?::[0-5][0-9](?::[0-5][0-9])?)?(?![0-9])|[0-9]{1,2}(?::[0-5][0-9](?::[0-5][0-9])?)? ?[ap](?:\.m\.?|m(?![a-z])))`],
    ["time_or_ratio", String.raw`[0-9]{1,6}:[0-9]{1,6}(?::[0-5][0-9])?(?![0-9])`],
    ["money", String.raw`(?:[+-]?[₩$€£¥] ?|[₩$€£¥] ?[+-])${NUMBER}(?: ?(?:만|억|조))?|${SIGNED}(?: ?(?:만|억|조))? ?(?:[₩$€£¥]|krw|usd|eur|gbp|jpy)(?![a-z])`],
    ["fraction", String.raw`[+-]?(?:[0-9]{1,6} )?[0-9]{1,12}/[0-9]{1,12}(?![0-9/])`],
    ["percent", String.raw`${SIGNED} ?%p?(?![a-z])`],
    ["temp", String.raw`${SIGNED} ?(?:°C|°F|°)(?![a-z])`],
    ["unit", String.raw`${SIGNED} ?(?:${SPEED_PAT}|${UNIT_PAT})(?![a-z0-9])`],
    ["num_hangul", String.raw`${SIGNED}(?:[가-힣]{1,20}| (?!제 ?(?:[0-9]|[IVXLCDM]))[가-힣]{1,20})`],
    ["number", SIGNED],
    ["abbrev", String.raw`(?:${ABBREV_PAT})\.(?![a-z])`],
    ["initialism", String.raw`(?:[a-z]\.){2,10}(?![a-z])`],
    ["amp_latin", String.raw`[a-z]{1,6}(?:&[a-z]{1,6}){1,3}(?![a-z])`],
    ["latin_word", String.raw`[a-z]{1,40}(?:-[a-z]{1,20}){0,3}`],
    ["hangul", String.raw`[가-힣]{1,100}`],
    ["pause", String.raw`…{1,20}|\.{2,20}|-{2,20}|[—―‒]`],
    ["middot", String.raw`[·ㆍ・•]`],
    ["spaces", String.raw` {1,1000}`],
    ["close_bracket", String.raw`[”’"'」』》〉】〕)\]}]`],
    ["open_bracket", String.raw`[“‘«‹「『《〈【〔(\[{]`],
    ["other", String.raw`[\s\S]`],
  ];
  const TOKEN = new RegExp(RULES.map(([, p]) => "(" + p + ")").join("|"), "gi");

  const NUM_HANGUL_SPLIT = new RegExp(String.raw`^(${SIGNED})( ?)([가-힣]{1,20})$`);
  const RANGE_HANGUL_SPLIT = new RegExp(String.raw`^(${INT}) ?([~–-]) ?(${INT})( ?)([가-힣]{1,20})$`);
  const RANGE_UNIT_SPLIT = new RegExp(String.raw`^(${SIGNED}) ?([~–-]) ?(${SIGNED}) ?(.+)$`);
  const RANGE_PCT_SPLIT = new RegExp(String.raw`^(${SIGNED}) ?([~–-]) ?(${SIGNED}) ?(%p?)$`, "i");
  const UNIT_SPLIT = new RegExp(String.raw`^(${SIGNED})( ?)(.+)$`);
  const JE_NUM_SPLIT = /^제 ?([0-9]{1,6})(?: ?([가-힣]{1,4}))?$/;
  const JE_ROMAN_SPLIT = /^제 ?([A-Za-z]{1,7}|[\u2160-\u217b])(?: ?([가-힣]{1,4}))?$/;
  const UNICODE_ROMAN_SPLIT = /^([\u2160-\u217b])(?: ?([가-힣]{1,2}))?$/;
  const ROMAN_COUNTER_SPLIT = /^([A-Za-z]{1,7}) ?([가-힣]{1,2})$/;
  const MONEY_SYM_RE = /[₩$€£¥]|krw|usd|eur|gbp|jpy/i;
  const SYM_MAP = toNullMap({
    "&": "앤드", "%": "퍼센트", "+": "플러스",
    "×": "곱하기", "÷": "나누기", "@": "골뱅이", "#": "샵",
  });
  const WEB_SYMS = toNullMap({
    ".": "점", "@": "골뱅이", "/": "슬래시", "-": "하이픈", "_": "밑줄",
    "+": "플러스", ":": "콜론", "?": "물음표", "&": "앤드", "=": "이퀄",
    "#": "샵", "%": "퍼센트", "~": "물결",
  });

  function asciiLower(str) {
    let out = "";
    for (let i = 0; i < str.length; i++) {
      const code = str.charCodeAt(i);
      out += (code >= 65 && code <= 90) ? String.fromCharCode(code + 32) : str[i];
    }
    return out;
  }

  function composeHangulJamo(text) {
    const out = [];
    const n = text.length;
    let i = 0;
    while (i < n) {
      const c = text.charCodeAt(i);
      if (c >= 0x1100 && c <= 0x1112 && i + 1 < n) {
        const v = text.charCodeAt(i + 1);
        if (v >= 0x1161 && v <= 0x1175) {
          const lIdx = c - 0x1100;
          const vIdx = v - 0x1161;
          let tIdx = 0;
          let step = 2;
          if (i + 2 < n) {
            const t = text.charCodeAt(i + 2);
            if (t >= 0x11A8 && t <= 0x11C2) {
              tIdx = t - 0x11A7;
              step = 3;
            }
          }
          out.push(String.fromCharCode(0xAC00 + (lIdx * 21 + vIdx) * 28 + tIdx));
          i += step;
          continue;
        }
      }
      out.push(text[i]);
      i += 1;
    }
    return out.join("");
  }

  function isHanjaChar(ch) {
    const cp = ch.charCodeAt(0);
    return (cp >= 0x3400 && cp <= 0x4DBF) || (cp >= 0x4E00 && cp <= 0x9FFF) || (cp >= 0xF900 && cp <= 0xFAFF);
  }

  function isGlossContent(inner) {
    let hasHanjaOrLatin = false;
    for (let i = 0; i < inner.length; i++) {
      const ch = inner[i];
      if (ch >= "가" && ch <= "힣") return false;
      if (isHanjaChar(ch) || (ch >= "A" && ch <= "Z") || (ch >= "a" && ch <= "z")) {
        hasHanjaOrLatin = true;
      } else if ((ch >= "0" && ch <= "9") || " .,'&·/-".includes(ch)) {
        continue;
      } else {
        return false;
      }
    }
    return hasHanjaOrLatin;
  }

  function stripGlosses(text) {
    return text.replace(GLOSS_RE, (m, prev, inner) => (isGlossContent(inner) ? prev : m));
  }

  function dueumChar(ch) {
    const code = ch.charCodeAt(0) - 0xAC00;
    if (code < 0 || code >= 11172) return ch;
    let cho = Math.floor(code / 588);
    const rem = code % 588;
    const jung = Math.floor(rem / 28);
    const jong = rem % 28;
    const isIot = jung === 2 || jung === 6 || jung === 7 || jung === 12 || jung === 17 || jung === 20;
    const isNonIot = jung === 0 || jung === 1 || jung === 8 || jung === 11 || jung === 13 || jung === 18;
    if (cho === 2 && isIot) cho = 11;
    else if (cho === 5 && isIot) cho = 11;
    else if (cho === 5 && isNonIot) cho = 2;
    return String.fromCharCode(0xAC00 + cho * 588 + jung * 28 + jong);
  }

  function isVowelOrNieun(ch) {
    const code = ch.charCodeAt(0) - 0xAC00;
    if (code < 0 || code >= 11172) return false;
    const jong = code % 28;
    return jong === 0 || jong === 4;
  }

  function choseongIndex(ch) {
    const code = ch.charCodeAt(0) - 0xAC00;
    if (code < 0 || code >= 11172) return -1;
    return Math.floor(code / 588);
  }

  function convertHanjaRun(run, precededByHangul, prevHangulChar) {
    const pieces = [];
    let i = 0;
    const n = run.length;
    while (i < n) {
      let matched = false;
      const maxL = Math.min(HANJA_MAX_COMPOUND, n - i);
      for (let len = maxL; len >= 2; len--) {
        const sub = run.slice(i, i + len);
        if (HANJA_COMPOUNDS[sub] !== undefined) {
          pieces.push([HANJA_COMPOUNDS[sub], true, sub]);
          i += len;
          matched = true;
          break;
        }
      }
      if (!matched) {
        const ch = run[i];
        const reading = HANJA_MAP[ch] || "";
        if (reading) pieces.push([reading, false, ch]);
        i += 1;
      }
    }
    if (!pieces.length) return "";

    const chars = [];
    for (let idx = 0; idx < pieces.length; idx++) {
      let [textPart, isComp, orig] = pieces[idx];
      if (!isComp && orig === "不" && idx + 1 < pieces.length) {
        const nextSyl = pieces[idx + 1][0][0];
        const cho = choseongIndex(nextSyl);
        if (cho === 3 || cho === 12) textPart = "부";
      }
      for (let j = 0; j < textPart.length; j++) chars.push([textPart[j], isComp]);
    }

    const out = [];
    for (let idx = 0; idx < chars.length; idx++) {
      let [syl, isComp] = chars[idx];
      if (!isComp) {
        if (idx === 0 && !precededByHangul) {
          syl = dueumChar(syl);
        } else {
          const prevSyl = out.length ? out[out.length - 1] : prevHangulChar;
          if (prevSyl && isVowelOrNieun(prevSyl)) {
            if (syl === "렬") syl = "열";
            else if (syl === "률") syl = "율";
          }
        }
      }
      out.push(syl);
    }
    return out.join("");
  }

  function convertHanja(text) {
    return text.replace(HANJA_RUN_RE, (match, offset) => {
      const prevCh = offset > 0 ? text[offset - 1] : "";
      const precededByHangul = prevCh >= "가" && prevCh <= "힣";
      return convertHanjaRun(match, precededByHangul, precededByHangul ? prevCh : "");
    });
  }

  function insertHeadingPauses(text) {
    if (!text.includes("\n")) return text;
    const lines = text.split("\n");
    const nonEmpty = [];
    for (let idx = 0; idx < lines.length; idx++) {
      if (lines[idx].trim()) nonEmpty.push(idx);
    }
    if (nonEmpty.length <= 1) return lines.join(" ");
    const lastNonEmpty = nonEmpty[nonEmpty.length - 1];
    for (const idx of nonEmpty) {
      if (idx === lastNonEmpty) continue;
      const stripped = lines[idx].trim();
      const tail = stripped.replace(/[”’"'」』》〉】〕)\]}]+$/, "");
      if (tail && !".?!;:—…,".includes(tail[tail.length - 1])) {
        if (HEADING_LINE.test(stripped)) lines[idx] = stripped + ".";
      }
    }
    return lines.join(" ");
  }

  function digitsMath(raw) {
    let out = "";
    for (let i = 0; i < raw.length; i++) {
      const c = raw.charCodeAt(i);
      if (c >= 48 && c <= 57) out += SINO_DIGIT[c - 48];
    }
    return out;
  }

  function digitsPhone(raw) {
    let out = "";
    for (let i = 0; i < raw.length; i++) {
      const c = raw.charCodeAt(i);
      if (c >= 48 && c <= 57) out += PHONE_DIGIT[c - 48];
    }
    return out;
  }

  function under10000(value) {
    const parts = [];
    const thousands = Math.floor(value / 1000);
    value %= 1000;
    const hundreds = Math.floor(value / 100);
    value %= 100;
    const tens = Math.floor(value / 10);
    const ones = value % 10;
    if (thousands) parts.push(thousands === 1 ? "천" : SINO_DIGIT[thousands] + "천");
    if (hundreds) parts.push(hundreds === 1 ? "백" : SINO_DIGIT[hundreds] + "백");
    if (tens) parts.push(tens === 1 ? "십" : SINO_DIGIT[tens] + "십");
    if (ones) parts.push(SINO_DIGIT[ones]);
    return parts.join("");
  }

  function sino(raw) {
    const cleaned = raw.replace(/,/g, "");
    if (!cleaned) return "영";
    if (cleaned.length > 4 * SINO_SCALES.length) return digitsMath(cleaned);
    const trimmed = cleaned.replace(/^0+/, "");
    if (!trimmed) return "영";
    const groups = [];
    const numChunks = Math.ceil(trimmed.length / 4);
    for (let offset = 0; offset < trimmed.length; offset += 4) {
      const end = trimmed.length - offset;
      const start = Math.max(0, end - 4);
      const chunkVal = Number(trimmed.slice(start, end));
      const scaleIdx = offset / 4;
      if (chunkVal) {
        const scale = SINO_SCALES[scaleIdx];
        if (scaleIdx === 1 && chunkVal === 1 && numChunks === 2) {
          groups.push(scale);
        } else {
          groups.push(under10000(chunkVal) + scale);
        }
      }
    }
    return groups.reverse().join(" ") || "영";
  }

  function nativeNum(value, prenominal = false) {
    if (value === 0) return "영";
    if (value < 0 || value >= 100) return sino(String(Math.abs(value)));
    if (prenominal && value === 20) return "스무";
    const tens = Math.floor(value / 10);
    const ones = value % 10;
    const onesStr = prenominal ? NATIVE_PRENOM[ones] : NATIVE_ONES[ones];
    return NATIVE_TENS[tens] + onesStr;
  }

  function decimal(raw, plusWord = "플러스", minusWord = "마이너스") {
    let sign = "";
    let body = raw;
    if (body.startsWith("+")) {
      sign = plusWord + " ";
      body = body.slice(1);
    } else if (body.startsWith("-")) {
      sign = minusWord + " ";
      body = body.slice(1);
    }
    const clean = body.replace(/,/g, "");
    const dotIdx = clean.indexOf(".");
    const whole = dotIdx === -1 ? clean : clean.slice(0, dotIdx);
    const frac = dotIdx === -1 ? "" : clean.slice(dotIdx + 1);
    const wholeStr = sino(whole || "0");
    if (dotIdx !== -1 && frac) return sign + wholeStr + " 점 " + digitsMath(frac);
    return sign + wholeStr;
  }

  function romanValue(raw) {
    if (!raw || !ROMAN_VALID_RE.test(raw)) return 0;
    const vals = { I: 1, V: 5, X: 10, L: 50, C: 100, D: 500, M: 1000 };
    let total = 0;
    let largest = 0;
    for (let i = raw.length - 1; i >= 0; i--) {
      const v = vals[raw[i]];
      total += v < largest ? -v : v;
      if (v > largest) largest = v;
    }
    return total;
  }

  function stripJosa(word) {
    if (!word) return "";
    const stripped = word.replace(STEM_JOSA_RE, "");
    return stripped || word;
  }

  function matchCounter(word) {
    for (let i = 0; i < ALL_COUNTERS.length; i++) {
      const counter = ALL_COUNTERS[i];
      if (word.startsWith(counter)) {
        const tail = word.slice(counter.length);
        if (!tail || JOSA_RE.test(tail)) return [counter, tail];
      }
    }
    return ["", ""];
  }

  function nextHangulWord(source, end) {
    const m = source.slice(end, end + 24).match(/^ {0,2}([가-힣]{1,12})/);
    return m ? m[1] : "";
  }

  function counterIsNative(counter, prevStem, prevCounter, nextWord, afterChar) {
    if (NATIVE_COUNTERS.has(counter)) return true;
    if (SINO_COUNTERS.has(counter)) return false;
    if (counter === "분") {
      if (prevCounter === "시") return false;
      if (PERSON_BUN_PREV.has(prevStem)) return true;
      if (nextWord && TIME_BUN_NEXT.some((cue) => nextWord.startsWith(cue))) return false;
      if (nextWord && PERSON_BUN_NEXT.some((cue) => nextWord.startsWith(cue))) return true;
      return false;
    }
    if (counter === "장") {
      if (afterChar === "." || afterChar === ":" || SINO_JANG_PREV.has(prevStem)) return false;
      return true;
    }
    if (counter === "번") {
      if (SINO_BEON_PREV.has(prevStem)) return false;
      if (nextWord && SINO_BEON_NEXT.some((cue) => nextWord.startsWith(cue))) return false;
      return true;
    }
    if (counter === "쪽") {
      return NATIVE_JJOK_PREV.has(prevStem);
    }
    return false;
  }

  function formatMonth(val, tail) {
    if (val >= 1 && val <= 12) return MONTHS[val] + tail;
    return sino(String(val)) + " 월" + tail;
  }

  function smallInt(digits) {
    const trimmed = digits.replace(/^0+/, "") || "0";
    return trimmed.length <= 9 ? Number(trimmed) : 1000;
  }

  function isDigitsOnly(s) {
    if (!s) return false;
    for (let i = 0; i < s.length; i++) {
      const c = s.charCodeAt(i);
      if (c < 48 || c > 57) return false;
    }
    return true;
  }

  function formatCounterNumber(numRaw, counter, tail, prevStem, prevCounter, nextWord, afterChar) {
    if (COMPOUND_SCALE_COUNTERS[counter] !== undefined) {
      const [scaleCh, unitCh] = COMPOUND_SCALE_COUNTERS[counter];
      const unsigned = numRaw.replace(/^[+-]+/, "").replace(/,/g, "");
      if (
        numRaw[0] !== "+" && numRaw[0] !== "-" &&
        !unsigned.includes(".") && isDigitsOnly(unsigned) &&
        smallInt(unsigned) === 1 && scaleCh === "만"
      ) {
        return scaleCh + " " + unitCh + tail;
      }
      return decimal(numRaw) + scaleCh + " " + unitCh + tail;
    }

    const hasSign = numRaw[0] === "+" || numRaw[0] === "-";
    const unsigned = numRaw.replace(/^[+-]+/, "").replace(/,/g, "");
    const isDecimal = unsigned.includes(".");

    if (counter === "월" && !hasSign && !isDecimal && isDigitsOnly(unsigned)) {
      return formatMonth(smallInt(unsigned), tail);
    }

    if (isDecimal || hasSign) {
      if (counter === "만" || counter === "억" || counter === "조") {
        return decimal(numRaw) + counter + tail;
      }
      return decimal(numRaw) + " " + counter + tail;
    }

    const val = smallInt(unsigned);
    if (counter === "번째") {
      if (val === 1) return "첫 번째" + tail;
      if (val >= 2 && val <= 99) return nativeNum(val, true) + " 번째" + tail;
      return sino(unsigned) + " 번째" + tail;
    }

    if (counter === "만" || counter === "억" || counter === "조") {
      if (val === 1 && counter === "만") return "만" + tail;
      return sino(unsigned) + counter + tail;
    }

    if (counterIsNative(counter, prevStem, prevCounter, nextWord, afterChar)) {
      if (val >= 1 && val <= 99) return nativeNum(val, true) + " " + counter + tail;
      return sino(unsigned) + " " + counter + tail;
    }

    return sino(unsigned) + " " + counter + tail;
  }

  function readTime(hour, minute, second = null, ampm = "") {
    const parts = [];
    if (ampm === "am") parts.push("오전");
    else if (ampm === "pm") parts.push("오후");
    const hStr = hour === 0 ? "영" : nativeNum(hour, true);
    parts.push(hStr + " 시");
    if (minute > 0 || (second !== null && second > 0)) {
      if (minute > 0) parts.push(sino(String(minute)) + " 분");
      else if (second !== null) parts.push("영 분");
    }
    if (second !== null) parts.push(sino(String(second)) + " 초");
    return parts.join(" ");
  }

  function readMoney(raw) {
    const m = raw.match(MONEY_SYM_RE);
    if (!m) return decimal(raw);
    const sym = asciiLower(m[0]);
    const [major, minor] = CURRENCIES[sym];
    let rest = (raw.slice(0, m.index) + raw.slice(m.index + m[0].length)).trim().replace(/^([+-]) +/, "$1");
    let scale = "";
    if (rest && (rest.endsWith("만") || rest.endsWith("억") || rest.endsWith("조"))) {
      scale = rest[rest.length - 1];
      rest = rest.slice(0, -1).trim();
    }
    let sign = "";
    if (rest.startsWith("+")) {
      sign = "플러스 ";
      rest = rest.slice(1);
    } else if (rest.startsWith("-")) {
      sign = "마이너스 ";
      rest = rest.slice(1);
    }
    const unsigned = rest.replace(/,/g, "");
    const dotIdx = unsigned.indexOf(".");
    const whole = dotIdx === -1 ? unsigned : unsigned.slice(0, dotIdx);
    const frac = dotIdx === -1 ? "" : unsigned.slice(dotIdx + 1);
    if (scale || dotIdx === -1 || !minor || frac.length > 2) {
      const numText = rest ? decimal(rest) : "영";
      return scale ? sign + numText + scale + " " + major : sign + numText + " " + major;
    }
    const parts = [];
    const wholeTrimmed = whole.replace(/^0+/, "");
    if (wholeTrimmed) parts.push(sino(wholeTrimmed) + " " + major);
    const centVal = Number(frac.padEnd(2, "0"));
    if (centVal) parts.push(sino(String(centVal)) + " " + minor);
    if (!parts.length) return sign + "영 " + major;
    return sign + parts.join(" ");
  }

  function readFraction(raw) {
    let sign = "";
    let body = raw;
    if (body.startsWith("+")) {
      sign = "플러스 ";
      body = body.slice(1);
    } else if (body.startsWith("-")) {
      sign = "마이너스 ";
      body = body.slice(1);
    }
    const [top, bottom] = body.split("/");
    const topParts = top.split(" ");
    const num = topParts[topParts.length - 1].replace(/^0+/, "") || "0";
    const den = bottom.replace(/^0+/, "") || "0";
    const base = den === "0" ? sino(num) + " 슬래시 영" : sino(den) + " 분의 " + sino(num);
    if (topParts.length === 2) {
      const wholeStr = sino(topParts[0]);
      const lastCh = wholeStr[wholeStr.length - 1];
      const hasBatchim = lastCh >= "가" && lastCh <= "힣" && ((lastCh.charCodeAt(0) - 0xAC00) % 28 !== 0);
      return sign + wholeStr + (hasBatchim ? "과 " : "와 ") + base;
    }
    return sign + base;
  }

  function readTemp(numRaw, unitRaw) {
    const u = asciiLower(unitRaw);
    const prefix = u === "°f" ? "화씨 " : "";
    if (u === "°c" || u === "°f") {
      if (numRaw.startsWith("-")) return prefix + "영하 " + decimal(numRaw.slice(1)) + " 도";
      if (numRaw.startsWith("+")) return prefix + "영상 " + decimal(numRaw.slice(1)) + " 도";
      return prefix + decimal(numRaw) + " 도";
    }
    return decimal(numRaw) + " 도";
  }

  function spellLatin(word) {
    const low = asciiLower(word);
    let out = "";
    for (let i = 0; i < low.length; i++) {
      const mapped = LETTER_NAMES[low[i]];
      if (mapped !== undefined) out += mapped;
    }
    return out;
  }

  function readLatinToken(word) {
    const low = asciiLower(word);
    if (LATIN_LEX[low] !== undefined) return LATIN_LEX[low];
    if (low.includes("-")) {
      return low.split("-").filter(Boolean).map((p) => (LATIN_LEX[p] !== undefined ? LATIN_LEX[p] : spellLatin(p))).join(" ");
    }
    return spellLatin(low);
  }

  function readWeb(raw) {
    const pieces = asciiLower(raw).match(/[a-z]+|[0-9]+|[^a-z0-9]/g) || [];
    const out = [];
    for (const piece of pieces) {
      const c = piece[0];
      if (c >= "0" && c <= "9") out.push(digitsPhone(piece));
      else if (c >= "a" && c <= "z") out.push(LATIN_LEX[piece] !== undefined ? LATIN_LEX[piece] : spellLatin(piece));
      else if (WEB_SYMS[piece] !== undefined) out.push(WEB_SYMS[piece]);
    }
    return out.join(" ");
  }

  function hasJosaOrEnd(source, end) {
    if (end >= source.length) return true;
    const ch = source[end];
    if (!(ch >= "가" && ch <= "힣")) return true;
    const m = source.slice(end, end + 12).match(/^[가-힣]{1,12}/);
    return Boolean(m && JOSA_RE.test(m[0]));
  }

  function isValidDate(month, day, year) {
    if (month < 1 || month > 12) return false;
    const leap = year % 4 === 0 && (year % 100 !== 0 || year % 400 === 0);
    const days = [31, leap ? 29 : 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];
    return day >= 1 && day <= days[month - 1];
  }

  function floatLess(aRaw, bRaw) {
    const aNeg = aRaw.startsWith("-");
    const bNeg = bRaw.startsWith("-");
    if (aNeg !== bNeg) return aNeg;
    const aClean = aRaw.replace(/^[+-]+/, "").replace(/,/g, "");
    const bClean = bRaw.replace(/^[+-]+/, "").replace(/,/g, "");
    const aDot = aClean.indexOf(".");
    const bDot = bClean.indexOf(".");
    const aW = (aDot === -1 ? aClean : aClean.slice(0, aDot)).replace(/^0+/, "") || "0";
    const bW = (bDot === -1 ? bClean : bClean.slice(0, bDot)).replace(/^0+/, "") || "0";
    const aF = aDot === -1 ? "" : aClean.slice(aDot + 1);
    const bF = bDot === -1 ? "" : bClean.slice(bDot + 1);
    let less;
    if (aW.length !== bW.length) less = aW.length < bW.length;
    else if (aW !== bW) less = aW < bW;
    else {
      const maxF = Math.max(aF.length, bF.length);
      less = aF.padEnd(maxF, "0") < bF.padEnd(maxF, "0");
    }
    return aNeg ? !less : less;
  }

  function normalize(text) {
    if (typeof text !== "string" || !text) return "";
    // Cap input at MAX_INPUT Unicode code points identically to Python.
    const cappedChars = [];
    for (const ch of text) {
      if (cappedChars.length === MAX_INPUT) break;
      cappedChars.push(ch);
    }
    const composed = composeHangulJamo(cappedChars.join(""));
    const translated = [];
    for (let i = 0; i < composed.length; i++) {
      const ch = composed[i];
      translated.push(TRANSLATE[ch] !== undefined ? TRANSLATE[ch] : ch);
    }
    let source = translated.join("");
    source = insertHeadingPauses(source);
    source = stripGlosses(source);
    source = convertHanja(source);

    const output = [];
    let hadSpace = true;
    let prevWasHangul = false;
    let prevWord = "";
    let prevCounter = "";
    let prevPunctBoundary = true;

    function emit(spoken, isHangulTok = false, attachDirect = false) {
      if (!spoken) return;
      if (!output.length) {
        output.push(spoken);
      } else if (attachDirect) {
        output[output.length - 1] += spoken;
      } else if (hadSpace) {
        output.push(spoken);
      } else if (",.?!;:—".includes(output[output.length - 1].slice(-1))) {
        output.push(spoken);
      } else if (isHangulTok) {
        output[output.length - 1] += spoken;
      } else {
        output.push(spoken);
      }
      hadSpace = false;
      prevWasHangul = isHangulTok;
    }

    for (const match of source.matchAll(TOKEN)) {
      let groupIdx = 1;
      while (groupIdx < match.length && match[groupIdx] === undefined) groupIdx++;
      const kind = RULES[groupIdx - 1][0];
      const original = match[0];
      const start = match.index;
      const end = start + original.length;
      const left = start > 0 ? source[start - 1] : "";
      const right = end < source.length ? source[end] : "";

      if (kind === "spaces") {
        hadSpace = true;
        continue;
      }
      if (kind === "close_bracket") continue;
      if (kind === "open_bracket") {
        if ("([{".includes(original) && prevWasHangul) hadSpace = true;
        continue;
      }

      let effective = original;
      if (
        (kind === "number" || kind === "unit" || kind === "percent" ||
         kind === "fraction" || kind === "money" || kind === "num_hangul" || kind === "temp") &&
        effective.startsWith("-") && left &&
        ((left >= "0" && left <= "9") || (left >= "A" && left <= "Z") || (left >= "a" && left <= "z"))
      ) {
        effective = effective.slice(1);
      }

      switch (kind) {
        case "web":
          emit(readWeb(effective));
          prevWord = "";
          prevCounter = "";
          prevPunctBoundary = false;
          break;
        case "iso_date": {
          const seps = [];
          for (let i = 0; i < effective.length; i++) {
            if ("-./".includes(effective[i])) seps.push(effective[i]);
          }
          const [yS, mS, dS] = effective.split(/[-./]/);
          const yI = Number(yS), mI = Number(mS), dI = Number(dS);
          if (seps.length === 2 && seps[0] === seps[1] && isValidDate(mI, dI, yI)) {
            emit(`${sino(yS)} 년 ${formatMonth(mI, "")} ${sino(dS)} 일`);
            prevWord = "일";
            prevCounter = "일";
          } else {
            emit(`${sino(yS)} ${sino(mS)} ${sino(dS)}`);
            prevWord = "";
            prevCounter = "";
          }
          prevPunctBoundary = false;
          break;
        }
        case "phone": {
          const groups = effective.split(/[- +]/).filter(Boolean);
          if (effective.startsWith("+82")) {
            emit("플러스 팔이, " + groups.slice(1).map(digitsPhone).join(", "));
          } else {
            emit(groups.map(digitsPhone).join(", "));
          }
          prevWord = "";
          prevCounter = "";
          prevPunctBoundary = false;
          break;
        }
        case "je_roman": {
          const m = effective.match(JE_ROMAN_SPLIT);
          const rStr = m ? m[1] : "";
          const cnt = (m && m[2]) || "";
          const val = UNICODE_ROMAN_VAL[rStr] !== undefined
            ? UNICODE_ROMAN_VAL[rStr]
            : (ASCII_UPPER_RE.test(rStr) ? romanValue(rStr) : 0);
          if (val >= 1 && val <= 39) {
            if (cnt && !hasJosaOrEnd(source, end)) {
              emit("제" + sino(String(val)));
              hadSpace = true;
              emit(cnt, true);
              prevWord = cnt;
              prevCounter = "";
            } else if (cnt === "세") {
              emit("제" + sino(String(val)) + "세");
              prevWord = "세";
              prevCounter = "세";
            } else if (cnt) {
              emit("제" + sino(String(val)) + " " + cnt);
              prevWord = cnt;
              prevCounter = cnt;
            } else {
              emit("제" + sino(String(val)));
              prevWord = "제";
              prevCounter = "";
            }
          } else {
            emit("제", true);
            hadSpace = true;
            emit(readLatinToken(rStr));
            if (cnt) emit(cnt, true);
            prevWord = cnt;
            prevCounter = "";
          }
          prevPunctBoundary = false;
          break;
        }
        case "unicode_roman": {
          const m = effective.match(UNICODE_ROMAN_SPLIT);
          const uCh = m[1];
          const cnt = m[2] || "";
          const val = UNICODE_ROMAN_VAL[uCh];
          if (cnt && !hasJosaOrEnd(source, end)) {
            emit(sino(String(val)));
            hadSpace = true;
            emit(cnt, true);
            prevWord = cnt;
            prevCounter = "";
          } else if (cnt === "세") {
            emit(sino(String(val)) + "세");
            prevWord = "세";
            prevCounter = "세";
          } else if (cnt) {
            emit(sino(String(val)) + " " + cnt);
            prevWord = cnt;
            prevCounter = cnt;
          } else {
            emit(sino(String(val)));
            prevWord = "";
            prevCounter = "";
          }
          prevPunctBoundary = false;
          break;
        }
        case "je_num": {
          const m = effective.match(JE_NUM_SPLIT);
          const numS = m[1];
          const cnt = m[2] || "";
          if (cnt && !hasJosaOrEnd(source, end)) {
            emit("제" + sino(numS));
            hadSpace = true;
            emit(cnt, true);
            prevWord = cnt;
            prevCounter = "";
          } else if (cnt === "세") {
            emit("제" + sino(numS) + "세");
            prevWord = "세";
            prevCounter = "세";
          } else if (cnt) {
            emit("제" + sino(numS) + " " + cnt);
            prevWord = cnt;
            prevCounter = cnt;
          } else {
            emit("제" + sino(numS));
            prevWord = "";
            prevCounter = "";
          }
          prevPunctBoundary = false;
          break;
        }
        case "roman_counter": {
          const m = effective.match(ROMAN_COUNTER_SPLIT);
          const rStr = m[1];
          const cnt = m[2];
          const val = ASCII_UPPER_RE.test(rStr) ? romanValue(rStr) : 0;
          if (val >= 1 && val <= 39 && hasJosaOrEnd(source, end)) {
            if (cnt === "세") emit(sino(String(val)) + "세");
            else emit(sino(String(val)) + " " + cnt);
            prevWord = cnt;
            prevCounter = cnt;
          } else {
            emit(readLatinToken(rStr));
            emit(cnt, true);
            prevWord = cnt;
            prevCounter = "";
          }
          prevPunctBoundary = false;
          break;
        }
        case "range_unit": {
          const m = effective.match(RANGE_UNIT_SPLIT);
          const [, aRaw, sep, bRaw, uRaw] = m;
          const uLow = asciiLower(uRaw);
          const joiner = (sep !== "-" || floatLess(aRaw, bRaw)) ? "에서 " : " ";
          if (uLow === "°c" || uLow === "°f" || uLow === "°") {
            const prefix = uLow === "°f" ? "화씨 " : "";
            const aT = (aRaw.startsWith("-") && uLow !== "°") ? "영하 " + decimal(aRaw.slice(1)) : decimal(aRaw);
            const bT = (bRaw.startsWith("-") && uLow !== "°") ? "영하 " + decimal(bRaw.slice(1)) : decimal(bRaw);
            emit(`${prefix}${aT}${joiner}${bT} 도`);
          } else if (SPEED_UNITS[uLow] !== undefined) {
            const [spPre, spPost] = SPEED_UNITS[uLow];
            emit(`${spPre} ${decimal(aRaw)}${joiner}${decimal(bRaw)} ${spPost}`);
          } else {
            emit(`${decimal(aRaw)}${joiner}${decimal(bRaw)} ${UNITS[uLow]}`);
          }
          prevWord = "";
          prevCounter = "";
          prevPunctBoundary = false;
          break;
        }
        case "range_percent": {
          const m = effective.match(RANGE_PCT_SPLIT);
          const [, aRaw, sep, bRaw, pctRaw] = m;
          const pct = asciiLower(pctRaw);
          const joiner = (sep !== "-" || floatLess(aRaw, bRaw)) ? "에서 " : " ";
          const unitLbl = pct === "%p" ? "퍼센트포인트" : "퍼센트";
          emit(`${decimal(aRaw)}${joiner}${decimal(bRaw)} ${unitLbl}`);
          prevWord = unitLbl;
          prevCounter = unitLbl;
          prevPunctBoundary = false;
          break;
        }
        case "range_hangul": {
          const m = effective.match(RANGE_HANGUL_SPLIT);
          const [, aRaw, sep, bRaw, , word] = m;
          const [cnt, tail] = matchCounter(word);
          const aClean = aRaw.replace(/,/g, "");
          const bClean = bRaw.replace(/,/g, "");
          const aInt = smallInt(aClean);
          const bInt = smallInt(bClean);
          const isRange = sep !== "-" || floatLess(aClean, bClean);
          if (cnt) {
            const prevStem = stripJosa(prevWord);
            const nextWord = AMBIGUOUS_COUNTERS.has(cnt) ? nextHangulWord(source, end) : "";
            if (!isRange) {
              emit(sino(aClean) + " " + formatCounterNumber(bRaw, cnt, tail, prevStem, prevCounter, nextWord, right));
            } else if (cnt === "월" && aInt >= 1 && aInt <= 12 && bInt >= 1 && bInt <= 12) {
              emit(`${MONTHS[aInt]}에서 ${MONTHS[bInt]}${tail}`);
            } else if (
              counterIsNative(cnt, prevStem, prevCounter, nextWord, right) &&
              aInt >= 1 && aInt <= 99 && bInt >= 1 && bInt <= 99
            ) {
              const key = `${aInt}-${bInt}`;
              if (NATIVE_RANGES[key] !== undefined) {
                emit(`${NATIVE_RANGES[key]} ${cnt}${tail}`);
              } else {
                emit(`${nativeNum(aInt, true)} ${cnt}에서 ${nativeNum(bInt, true)} ${cnt}${tail}`);
              }
            } else if (COMPOUND_SCALE_COUNTERS[cnt] !== undefined) {
              const [sc, un] = COMPOUND_SCALE_COUNTERS[cnt];
              emit(`${sino(aClean)}에서 ${sino(bClean)}${sc} ${un}${tail}`);
            } else {
              emit(`${sino(aClean)}에서 ${sino(bClean)} ${cnt}${tail}`);
            }
            prevWord = word;
            prevCounter = cnt;
          } else {
            const joiner = isRange ? "에서 " : " ";
            emit(`${sino(aClean)}${joiner}${sino(bClean)} ${word}`);
            prevWord = word;
            prevCounter = "";
          }
          prevPunctBoundary = false;
          break;
        }
        case "range_bare": {
          const parts = effective.split(/ ?[~–] ?/);
          emit(`${decimal(parts[0])}에서 ${decimal(parts[1])}`);
          prevWord = "";
          prevCounter = "";
          prevPunctBoundary = false;
          break;
        }
        case "ampm_time": {
          const low = asciiLower(effective).replace(/[. ]/g, "");
          const ampm = low.includes("am") ? "am" : "pm";
          const clock = low.replace("am", "").replace("pm", "");
          const cparts = clock.split(":").map(Number);
          const hI = cparts[0];
          const mI = cparts.length >= 2 ? cparts[1] : 0;
          const sI = cparts.length === 3 ? cparts[2] : null;
          if (hI >= 0 && hI <= 24 && mI >= 0 && mI <= 59) {
            emit(readTime(hI, mI, sI, ampm));
            prevWord = sI !== null ? "초" : (mI ? "분" : "시");
            prevCounter = prevWord;
          } else {
            emit(cparts.map((p) => sino(String(p))).join(" 대 "));
            prevWord = "";
            prevCounter = "";
          }
          prevPunctBoundary = false;
          break;
        }
        case "time_or_ratio": {
          const cpartsRaw = effective.split(":");
          if (cpartsRaw.length === 3) {
            const hI = Number(cpartsRaw[0]), mI = Number(cpartsRaw[1]), sI = Number(cpartsRaw[2]);
            if (cpartsRaw[0].length <= 2 && hI >= 0 && hI <= 23 && cpartsRaw[1].length === 2 && mI >= 0 && mI <= 59) {
              emit(readTime(hI, mI, sI));
              prevWord = "초";
              prevCounter = "초";
            } else {
              emit(cpartsRaw.map(sino).join(" 대 "));
              prevWord = "";
              prevCounter = "";
            }
          } else {
            const [aS, bS] = cpartsRaw;
            const aI = Number(aS), bI = Number(bS);
            const isClock = (
              aS.length <= 2 &&
              bS.length === 2 &&
              aI >= 0 && aI <= 24 &&
              bI >= 0 && bI <= 59 &&
              (aI < 24 || bI === 0) &&
              !RATIO_PREV.has(stripJosa(prevWord))
            );
            if (isClock) {
              emit(readTime(aI, bI));
              prevWord = bI ? "분" : "시";
              prevCounter = prevWord;
            } else {
              emit(`${sino(aS)} 대 ${sino(bS)}`);
              prevWord = "";
              prevCounter = "";
            }
          }
          prevPunctBoundary = false;
          break;
        }
        case "money":
          emit(readMoney(effective));
          prevWord = "";
          prevCounter = "";
          prevPunctBoundary = false;
          break;
        case "fraction":
          emit(readFraction(effective));
          prevWord = "";
          prevCounter = "";
          prevPunctBoundary = false;
          break;
        case "percent": {
          const low = asciiLower(effective);
          if (low.endsWith("%p")) {
            emit(decimal(effective.slice(0, -2).trim()) + " 퍼센트포인트");
            prevWord = "퍼센트포인트";
          } else {
            emit(decimal(effective.slice(0, -1).trim()) + " 퍼센트");
            prevWord = "퍼센트";
          }
          prevCounter = prevWord;
          prevPunctBoundary = false;
          break;
        }
        case "temp": {
          const m = effective.match(UNIT_SPLIT);
          emit(readTemp(m[1], m[3]));
          prevWord = "도";
          prevCounter = "도";
          prevPunctBoundary = false;
          break;
        }
        case "unit": {
          const m = effective.match(UNIT_SPLIT);
          const [, numS, spU, uOrig] = m;
          const uLow = asciiLower(uOrig);
          if (SPEED_UNITS[uLow] !== undefined) {
            const [spPre, spPost] = SPEED_UNITS[uLow];
            emit(`${spPre} ${decimal(numS)} ${spPost}`);
          } else if (
            (uOrig === "in" || uOrig === "l" || uOrig === "a" || uOrig === "v" || uOrig === "w") &&
            spU &&
            ((right && ((right >= "A" && right <= "Z") || (right >= "a" && right <= "z"))) ||
             uOrig === "a" || uOrig === "v" || uOrig === "w")
          ) {
            emit(decimal(numS) + " " + readLatinToken(uOrig));
          } else {
            emit(decimal(numS) + " " + UNITS[uLow]);
          }
          prevWord = "";
          prevCounter = "";
          prevPunctBoundary = false;
          break;
        }
        case "num_hangul": {
          const m = effective.match(NUM_HANGUL_SPLIT);
          const [, numS, spC, word] = m;
          const [cnt, tail] = matchCounter(word);
          if (cnt) {
            const prevStem = stripJosa(prevWord);
            const nextWord = AMBIGUOUS_COUNTERS.has(cnt) ? nextHangulWord(source, end) : "";
            emit(formatCounterNumber(numS, cnt, tail, prevStem, prevCounter, nextWord, right));
            prevWord = word;
            prevCounter = cnt;
          } else {
            const numSpoken = (
              isDigitsOnly(numS) &&
              ((numS.length > 1 && numS[0] === "0") || ID_PREV.has(stripJosa(prevWord)))
            ) ? digitsPhone(numS) : decimal(numS);
            emit(numSpoken);
            if (spC || !JOSA_RE.test(word)) hadSpace = true;
            emit(word, true);
            prevWord = word;
            prevCounter = "";
          }
          prevPunctBoundary = false;
          break;
        }
        case "number": {
          if (isDigitsOnly(effective) && ((effective.length > 1 && effective[0] === "0") || ID_PREV.has(stripJosa(prevWord)))) {
            emit(digitsPhone(effective));
          } else {
            emit(decimal(effective));
          }
          prevWord = "";
          prevCounter = "";
          prevPunctBoundary = false;
          break;
        }
        case "abbrev": {
          const key = asciiLower(effective.slice(0, -1));
          emit(ABBREVIATIONS[key]);
          if ((key === "etc" || key === "p" || key === "pp") && !source.slice(end).trim()) {
            emit(".", false, true);
            prevPunctBoundary = true;
          } else {
            prevPunctBoundary = false;
          }
          prevWord = ABBREVIATIONS[key];
          prevCounter = "";
          break;
        }
        case "initialism":
          emit(spellLatin(effective.replace(/\./g, "")));
          prevWord = "";
          prevCounter = "";
          prevPunctBoundary = false;
          break;
        case "amp_latin":
          emit(effective.split("&").map(readLatinToken).join(" 앤드 "));
          prevWord = "";
          prevCounter = "";
          prevPunctBoundary = false;
          break;
        case "latin_word": {
          const val = ASCII_UPPER_RE.test(effective) ? romanValue(effective) : 0;
          const isHeadingRoman = (
            val >= 1 && val <= 39 &&
            prevPunctBoundary &&
            right === "." &&
            (end + 1 >= source.length || source[end + 1] === " ")
          );
          const isContextRoman = val > 0 && ROMAN_PREV.has(stripJosa(prevWord));
          if (isHeadingRoman || isContextRoman) emit(sino(String(val)));
          else emit(readLatinToken(effective));
          prevWord = "";
          prevCounter = "";
          prevPunctBoundary = false;
          break;
        }
        case "hangul":
          emit(effective, true);
          prevWord = effective;
          prevCounter = "";
          prevPunctBoundary = false;
          break;
        case "pause":
          if (!output.length || output[output.length - 1] !== "—") output.push("—");
          hadSpace = true;
          prevWasHangul = false;
          prevWord = "";
          prevCounter = "";
          prevPunctBoundary = true;
          break;
        case "middot":
          if (output.length && !",.?!;:—".includes(output[output.length - 1].slice(-1))) {
            output[output.length - 1] += ",";
          }
          hadSpace = true;
          prevWasHangul = false;
          prevWord = "";
          prevCounter = "";
          prevPunctBoundary = false;
          break;
        default:
          if (",.?!;:".includes(effective)) {
            if (output.length) {
              if (!((effective === "," || effective === ".") && output[output.length - 1].slice(-1) === effective)) {
                output[output.length - 1] += effective;
              }
            }
            hadSpace = true;
            prevWasHangul = false;
            if (".?!:".includes(effective)) prevPunctBoundary = true;
          } else if (effective === "-" && left === " " && right === " ") {
            if (!output.length || output[output.length - 1] !== "—") output.push("—");
            hadSpace = true;
            prevWasHangul = false;
            prevPunctBoundary = true;
          } else if (SYM_MAP[effective] !== undefined) {
            emit(SYM_MAP[effective]);
            prevWord = "";
            prevCounter = "";
            prevPunctBoundary = false;
          } else {
            hadSpace = true;
            prevWasHangul = false;
          }
      }
    }
    return output.join(" ");
  }

  const api = { normalize };
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.TinyVocaKoNormalize = api;
})(globalThis);
