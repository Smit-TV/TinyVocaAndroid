"""Tiny Voca Fast for Android: words that pypinyin, from which all Chinese front ends take their readings, reads with the wrong one of a
character's sounds (长时间 as zhǎng). teach() adds them to its phrases. They were found by comparing common words with the reader of
kevinzhow/mili-tts, and chosen by hand: that reader has mistakes of its own."""

_READ = {  # the character and how it is read in these words
	"长 chang2": "体长 全长 古长堤 最长 步长 片长 绵长 边长 长三角 长丝 长丰 长传 长住 长信 长凳 长嘴 长垣 长堤 长宁 长宽 长山 长岛 长岭 长平 长庆 长效 长时间 长桌 "
	"长椅 长此下去 长治 长清区 长湖 长滩 长班 长白 长盛不衰 长绳 长脚 长臂 长航 长荣 长葛 长裙 长距离 长路 长轴 长辛店 长野 长阳 长陵 长鞭 长顺 长风 长骨",
	"为 wei2": "不失为 不愧为 不足为怪 为伴 为先 为准 为官 为重 为辅 以史为鉴 何为 列为 化为 华为 变为 变废为宝 合为 名为 喻为 大为 定为 实为 尤为 广为 广为流传 应为 "
	"成其为 最为 有所为 沦为 眼见为实 称之为 结为 聘为 自称为 视为 评为 误认为 身为 颇为 题为",
	"地 de5": "一个劲地 伤心地 似地 倏地 具体地说 呆呆地 呼呼地 忽地 悄悄地 慢慢地 渐渐地 紧紧地 死死地 淡淡地 深深地 猛地 甜甜地 痴痴地 白白地 直直地 稳稳地 系统地 细细地 "
	"般地 蓦地 轻轻地 远远地 重重地 长长地 闷闷地 静静地 高高地 默默地 不断地 不停地 认真地 仔细地 迅速地 突然地 好好地",
	"只 zhi1": "两只 三只 四只 五只 六只 七只 八只 九只 十只 几只 一百只 几十只 几百只",
	"藏 zang4": "川藏 汉藏 藏区 藏文 藏语 青藏",
	"勒 le4": "伏尔加格勒 克莱斯勒 列宁格勒 加勒比 加里宁格勒 希特勒",
	"什 shi2": "布什 纳什 卡什 塔什干 塔什库尔干 克什克腾旗 巴什基尔 卡文迪什 什刹海 什叶派 乌什",
	"都 du1": "丰都 加德满都 商都 宁都 宜都 昌都 武都 乌尔都语",
	"曲 qu3": "一曲 名曲 合唱曲 器乐曲 进行曲", "曲 qu1": "静脉曲张",
	"曾 zeng1": "曾侯乙 曾国荃 曾国藩 曾庆红 曾巩 曾培炎",
	"干 gan1": "乌干达 干妈 干季 干热 干眼症 干重 塔克拉玛干",
	"耶 ye1": "耶路撒冷 耶鲁",
	"重 chong2": "多重 两重 重回 重塑 重开 重振 重排 重整 重构 重置 重蹈",
	"应 ying4": "应力 应激 应诉 应天 宋应星 应县 接应 以不变应万变",
	"切 qie1": "切块 切碎 切线 剪切 横切",
	"发 fa4": "假发 发丝 发梢 染发 美发 银发 毫发",
	"粘 nian2": "粘度 粘性 粘滞 粘膜",
	"中 zhong4": "刺中 射中 投中 猜中 选中",
	"倒 dao3": "击倒 吓倒 吹倒 按倒 推倒 撞倒 昏倒 病倒",
	"尽 jin4": "倾尽 受尽 想尽 意犹未尽 燃尽 用尽 费尽",
	"舍 she4": "客舍 屋舍 精舍 馆舍",
	"鲜 xian3": "朝鲜",
	"卜 bu3": "李卜克 阿卜杜 易卜拉欣 易卜生",
	"脊 ji3": "屋脊 山脊 脊柱 脊梁 脊神经 脑脊液 高压脊",
	"将 jiang4": "中郎将 偏将 副将 爱将 麻将",
	"颇 po1": "偏颇 颇丰 颇为 颇具 颇感 颇负盛名",
	"行 hang2": "支行 世行",
	"调 tiao2": "可调 微调 调相 调速 调酒",
	"框 kuang4": "对话框 方框 框架 框框 窗框 镜框 门框",
	"弹 tan2": "弹唱 弹奏 弹指 弹跳 弹压",
	"分 fen4": "糖分 情分 缘分 职分 有分寸",
	"着 zhuo2": "身着 着实 着床", "着 zhao2": "用不着 着地",
	"椎 zhui1": "椎体 椎间盘 椎骨 颈椎",
	"了 liao3": "不得了 受得了 要不了",
	"似 si4": "看似 颇似",
	"乐 yue4": "室内乐 爱乐",
	"泊 bo2": "尼泊尔 莫泊桑",
	"掺 chan1": "掺假 掺入 掺杂 掺水",
	"划 hua2": "划伤 划痕 划破",
	"难 nan4": "救难 有难同当",
	"澎 peng2": "澎湃 澎湖",
	"挨 ai2": "挨批 挨整 挨斗",
	"萎 wei3": "萎缩 萎顿 萎黄",
	"血 xue4": "出血性 出血热 脑出血",
	"薄 bo2": "薄一波",
	"差 cha1": "价差 差速器 相位差",
	"哮 xiao4": "咆哮 哮喘",
	"甸 dian4": "缅甸 草甸 蔡甸区",
	"幢 zhuang4": "一幢 两幢",
	"没 mo4": "功不可没 隐没",
	"圈 juan4": "猪圈 圈养",
	"峒 tong2": "崆峒",
	"轧 zha2": "轧制",
	"还 huan2": "退耕还林",
	"创 chuang1": "创可贴 微创",
	"岗 gang1": "花岗岩",
	"处 chu3": "处在 身处",
	"卷 juan4": "卷首 问卷 各卷",
	"大 dai4": "大夫",
	"刹 cha4": "什刹海",
	"会 kuai4": "会稽山",
	"伺 si4": "伺服",
	"芎 xiong1": "川芎",
	"朝 chao2": "朝阳门",
	"空 kong1": "空地导弹",
	"浚 xun4": "浚县",
	"漯 luo4": "漯河",
	"珲 hun2": "珲春",
	"凹 wa1": "贾平凹",
	"句 gou1": "高句丽",
	"奔 ben4": "直奔",
	"冠 guan4": "冠以",
	"待 dai1": "待会儿",
	"种 zhong4": "接种",
	"混 hun2": "混蛋",
	"当 dang4": "正当性",
	"旋 xuan4": "旋风",
	"挑 tiao3": "挑起",
	"供 gong4": "供述",
	"压 ya4": "压根",
	"兴 xing1": "生意兴隆",
	"任 ren2": "任贤齐",
}
_taught = False


def teach():
	global _taught
	if _taught:
		return
	import pypinyin
	from pypinyin.contrib.tone_convert import to_tone
	phrases = {}
	for key, words in _READ.items():
		character, sound = key.split()
		sound = to_tone(sound.removesuffix("5"))
		for word in words.split():
			readings = phrases.get(word) or pypinyin.pinyin(word)
			phrases[word] = [[sound] if c == character else r for c, r in zip(word, readings)]
	pypinyin.load_phrases_dict(phrases)
	_taught = True
