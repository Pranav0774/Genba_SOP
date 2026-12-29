import re

_PAIRS = (
    "运運 证証 转転 车車 动動 认認 确確 检検 设設 复復 开開 关関 钢鋼 铁鉄 电電 线線 须須 应応 对対 "
    "时時 间間 过過 进進 发発 问問 题題 个個 业業 场場 构構 护護 误誤 备備 记記 员員 师師 质質 实実 "
    "现現 规規 则則 报報 压圧 载載 负負 缩縮 无無 绳縄 紧緊 态態 输輸 监監 视視 测測 试試 验験 变変 "
    "换換 调調 节節 择択 选選 项項 严厳 营営 响響 环環 险険 难難 满満 执執 轮輪 离離 边辺 远遠 层層 "
    "总総 经経 济済 结結 论論 统統 领領 导導 门門 插挿 强強 风風"
).split()
_TABLE = str.maketrans({pair[0]: pair[1] for pair in _PAIRS})
_SIMPLIFIED = {pair[0] for pair in _PAIRS}
_IDEOGRAPH = re.compile(r"[㐀-鿿]")

_opencc = None


def _not_in_japanese_encoding(ch):
    try:
        ch.encode("cp932")
        return False
    except UnicodeEncodeError:
        return True


def _opencc_converters():
    global _opencc
    if _opencc is None:
        try:
            import opencc

            _opencc = (opencc.OpenCC("s2t"), opencc.OpenCC("t2jp"))
        except ImportError:
            print("WARNING: OpenCC is not installed (pip install -r requirements.txt); "
                  "Chinese characters outside the built-in table are not converted.")
            _opencc = False
    return _opencc or None


def _convert_character(ch):
    converters = _opencc_converters()
    if not converters:
        return ch
    s2t, t2jp = converters
    converted = t2jp.convert(s2t.convert(ch))
    return converted if len(converted) == 1 and not _not_in_japanese_encoding(converted) else ch


def to_japanese_kanji(text):
    text = text.translate(_TABLE)
    if not any(_not_in_japanese_encoding(ch) for ch in _IDEOGRAPH.findall(text)):
        return text
    return "".join(
        _convert_character(ch) if _IDEOGRAPH.match(ch) and _not_in_japanese_encoding(ch) else ch
        for ch in text
    )


def non_japanese_characters(text):
    return [ch for ch in _IDEOGRAPH.findall(text) if _not_in_japanese_encoding(ch) or ch in _SIMPLIFIED]
