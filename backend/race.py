"""识别帖子所属大奖赛：从标题/简介中匹配已知赛道关键词（关键词后必须
紧跟「站」或「大奖赛」，避免「中国车手」「美国车队」「还是坚定地站…」
这类误判），统一归一化为规范「XX站」名；匹配不到具体分站时归为「赛季整体」。

别名统一：银石→英国站、蒙扎→意大利站、斯帕→比利时站、巴库→阿塞拜疆站、
艾米利亚/罗马涅/伊莫拉→伊莫拉站、巴西/圣保罗/英特拉格斯→圣保罗站、
马德里→西班牙站（2026 第 14 站西班牙大奖赛在马德里举办）、
雪邦→巴林站（2026 第 16 站巴林大奖赛在雪邦举办）。
"""
import re

SEASON_WIDE = "赛季整体"

# 已知大奖赛关键词 → 规范站名
_KEYWORD_MAP = [
    ("沙特阿拉伯", "沙特阿拉伯站"),
    ("沙特", "沙特阿拉伯站"),
    ("吉达", "沙特阿拉伯站"),
    ("阿布扎比", "阿布扎比站"),
    ("澳大利亚", "澳大利亚站"),
    ("墨尔本", "澳大利亚站"),
    ("巴林", "巴林站"),
    ("萨基尔", "巴林站"),
    ("雪邦", "巴林站"),
    ("日本", "日本站"),
    ("铃鹿", "日本站"),
    ("中国", "中国站"),
    ("上海", "中国站"),
    ("迈阿密", "迈阿密站"),
    ("艾米利亚", "伊莫拉站"),
    ("罗马涅", "伊莫拉站"),
    ("伊莫拉", "伊莫拉站"),
    ("摩纳哥", "摩纳哥站"),
    ("加拿大", "加拿大站"),
    ("蒙特利尔", "加拿大站"),
    ("巴塞罗那", "巴塞罗那站"),
    ("加泰罗尼亚", "巴塞罗那站"),
    ("加泰", "巴塞罗那站"),
    ("西班牙", "西班牙站"),
    ("马德里", "西班牙站"),
    ("奥地利", "奥地利站"),
    ("英国", "英国站"),
    ("银石", "英国站"),
    ("比利时", "比利时站"),
    ("斯帕", "比利时站"),
    ("匈牙利", "匈牙利站"),
    ("布达佩斯", "匈牙利站"),
    ("荷兰", "荷兰站"),
    ("赞德沃特", "荷兰站"),
    ("意大利", "意大利站"),
    ("蒙扎", "意大利站"),
    ("阿塞拜疆", "阿塞拜疆站"),
    ("巴库", "阿塞拜疆站"),
    ("新加坡", "新加坡站"),
    ("美国", "美国站"),
    ("奥斯汀", "美国站"),
    ("墨西哥", "墨西哥站"),
    ("墨西哥城", "墨西哥站"),
    ("圣保罗", "圣保罗站"),
    ("英特拉格斯", "圣保罗站"),
    ("巴西", "圣保罗站"),
    ("拉斯维加斯", "拉斯维加斯站"),
    ("卡塔尔", "卡塔尔站"),
    ("卢赛尔", "卡塔尔站"),
    ("马来西亚", "马来西亚站"),
    ("德国", "德国站"),
    ("法国", "法国站"),
    ("土耳其", "土耳其站"),
    ("俄罗斯", "俄罗斯站"),
    ("索契", "俄罗斯站"),
    ("葡萄牙", "葡萄牙站"),
    ("越南", "越南站"),
    ("韩国", "韩国站"),
    ("印度", "印度站"),
]

_ALT = "|".join(k for k, _ in sorted(_KEYWORD_MAP, key=lambda x: -len(x[0])))
# 关键词后须紧跟「大奖赛」「站」或「正赛」（可隔空格），避免「中国车手」
# 「还是坚定地站」等误判；「XX 正赛」是五星体育回放标题的常见格式
_KW_RE = re.compile(rf"({_ALT})(?:大奖赛|站|\s*正赛)")
_MAP = dict(_KEYWORD_MAP)

# 英文关键词 → 规范站名（Reddit 等英文源用）
_EN_MAP = {
    "Abu Dhabi": "阿布扎比站", "Yas Marina": "阿布扎比站",
    "Australian": "澳大利亚站", "Australia": "澳大利亚站", "Melbourne": "澳大利亚站",
    "Sakhir": "巴林站", "Bahrain": "巴林站", "Sepang": "巴林站",
    "Japanese": "日本站", "Japan": "日本站", "Suzuka": "日本站",
    "Chinese": "中国站", "China": "中国站", "Shanghai": "中国站",
    "Miami": "迈阿密站",
    "Emilia": "伊莫拉站", "Imola": "伊莫拉站",
    "Monaco": "摩纳哥站",
    "Canadian": "加拿大站", "Canada": "加拿大站", "Montreal": "加拿大站",
    "Barcelona": "巴塞罗那站", "Catalunya": "巴塞罗那站", "Catalonia": "巴塞罗那站",
    "Spanish": "西班牙站", "Spain": "西班牙站", "Madrid": "西班牙站",
    "Austrian": "奥地利站", "Austria": "奥地利站", "Spielberg": "奥地利站",
    "British": "英国站", "Britain": "英国站", "Silverstone": "英国站",
    "Belgian": "比利时站", "Belgium": "比利时站", "Spa": "比利时站",
    "Hungarian": "匈牙利站", "Hungary": "匈牙利站", "Hungaroring": "匈牙利站", "Budapest": "匈牙利站",
    "Dutch": "荷兰站", "Netherlands": "荷兰站", "Zandvoort": "荷兰站",
    "Italian": "意大利站", "Italy": "意大利站", "Monza": "意大利站",
    "Azerbaijan": "阿塞拜疆站", "Baku": "阿塞拜疆站",
    "Singapore": "新加坡站",
    "United States": "美国站", "American": "美国站", "Austin": "美国站", "COTA": "美国站",
    "Mexican": "墨西哥站", "Mexico": "墨西哥站",
    "Sao Paulo": "圣保罗站", "Interlagos": "圣保罗站", "Brazilian": "圣保罗站", "Brazil": "圣保罗站",
    "Las Vegas": "拉斯维加斯站", "Vegas": "拉斯维加斯站",
    "Qatar": "卡塔尔站", "Lusail": "卡塔尔站",
    "Saudi Arabian": "沙特阿拉伯站", "Jeddah": "沙特阿拉伯站", "Saudi": "沙特阿拉伯站",
    "United States": "美国站", "US": "美国站", "American": "美国站", "Austin": "美国站", "COTA": "美国站",
}
_EN_MAP_CI = {k.lower(): v for k, v in _EN_MAP.items()}
_EN_ALT = "|".join(sorted(_EN_MAP, key=lambda x: -len(x)))
# 「XX GP / XX Grand Prix」形式
_EN_GP_RE = re.compile(rf"({_EN_ALT})\s*(?:GP|Grand\s*Prix)\b", re.IGNORECASE)
# 赛道专名单独出现（Suzuka、Monza 等），用词边界避免误判
_EN_VENUE_ALT = "|".join(sorted((
    "Suzuka", "Monza", "Monaco", "Imola", "Spa", "Baku", "Silverstone", "Interlagos",
    "Hungaroring", "Zandvoort", "Lusail", "Jeddah", "Sepang", "Melbourne", "Barcelona",
    "Madrid", "Austin", "COTA", "Vegas", "Sakhir", "Spielberg", "Montreal", "Shanghai",
    "Miami", "Yas Marina", "Abu Dhabi", "Las Vegas", "Sao Paulo",
), key=lambda x: -len(x)))
_EN_VENUE_RE = re.compile(rf"\b({_EN_VENUE_ALT})\b", re.IGNORECASE)

# 当前赛季（2026）各分站的规范站名，按赛历顺序；抓取流水线逐站搜索用
SEASON_RACES = [
    "澳大利亚站", "中国站", "日本站", "迈阿密站", "加拿大站", "摩纳哥站",
    "巴塞罗那站", "奥地利站", "英国站", "比利时站", "匈牙利站", "荷兰站",
    "意大利站", "西班牙站", "阿塞拜疆站", "巴林站", "新加坡站", "美国站",
    "墨西哥站", "圣保罗站", "拉斯维加斯站", "卡塔尔站", "阿布扎比站",
]


def detect_race(*texts):
    """从多段文本（标题在前，优先）中识别分站名，返回「美国站」或「赛季整体」。"""
    text = " ".join(t for t in texts if t)
    if not text:
        return SEASON_WIDE
    m = _KW_RE.search(text)
    if m:
        return _MAP[m.group(1)]
    m = _EN_GP_RE.search(text)
    if m:
        return _EN_MAP_CI[m.group(1).lower()]
    m = _EN_VENUE_RE.search(text)
    if m:
        return _EN_MAP_CI[m.group(1).lower()]
    return SEASON_WIDE


def to_gp_name(race):
    """「迈阿密站」→「迈阿密大奖赛」，用于构造 B站搜索词。
    B站搜索对「XX站」拆词太松（返回热门站内容），「XX大奖赛」才是有效词。"""
    if race.endswith("站"):
        return race[:-1] + "大奖赛"
    return race
