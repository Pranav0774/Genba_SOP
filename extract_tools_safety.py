import os
import requests
import re
import time
import difflib

import config

OLLAMA_URL = config.OLLAMA_URL
MODEL = config.TEXT_MODEL

MAX_ATTEMPTS = 3
RETRY_BACKOFF_SECONDS = 5
REQUEST_TIMEOUT_SECONDS = 600

from video_config import video_and_language

VIDEO_NAME, LANGUAGE = video_and_language("jap_03")

SOURCE_DIR = "Transcript_vocab_v3" if LANGUAGE == "Japanese" else "Ground_Truth"
SOURCE_SUFFIX = "" if LANGUAGE == "Japanese" else "_ground_truth"
TRANSCRIPT_PATH = config.reference_path(LANGUAGE, SOURCE_DIR, f"{VIDEO_NAME}{SOURCE_SUFFIX}.txt")
if not os.path.exists(TRANSCRIPT_PATH):
    # a new video has no hand-written ground truth, so use its speech-recognition transcript
    TRANSCRIPT_PATH = config.reference_path(LANGUAGE, "Transcript", f"{VIDEO_NAME}.txt")
OUTPUT_PATH = config.sops_path(LANGUAGE, f"{VIDEO_NAME}_tools_safety.txt")

PROMPT_TEMPLATE = """You are analyzing a spoken workplace training transcript to extract two lists for a Standard Operating Procedure (SOP) document.

Read the transcript below and produce:

1. TOOLS AND MATERIALS
A list of every distinct tool, machine, or material mentioned as being used in the task. Use short, clear names (e.g. "Jigsaw", "2x4 lumber", "Pocket hole jig"). Go through the whole transcript from start to end. Include small items and accessories too (for example pins, clips, markers, tape, a foot pedal, attachments, the manual) and the material being worked on (for example fabric, boards). Do not repeat duplicates. Do NOT list sponsor products, brands or equipment that is only advertised or mentioned in passing (for example a battery pack the host promotes) and is not used to do the task.

2. SAFETY POINTS
A list of any safety-relevant details mentioned or implied — protective equipment, hazards, warnings, or careful-handling instructions. Safety advice is often said casually, not as a warning (for example advice that keeps the work, a tool or a machine secure and stable, keeps hands clear, or controls dust). Include it. If nothing safety-relevant is mentioned, write "None mentioned in transcript" under this section, rather than inventing one.

Transcript:
---
{transcript}
---

Output in exactly this format, nothing else:

TOOLS AND MATERIALS
- item
- item

SAFETY POINTS
- item
- item
"""


PROMPT_TEMPLATE_JA = """You are analyzing a spoken Japanese workplace training transcript (produced by speech recognition, so some words may be misrecognized) to extract two lists for a Standard Operating Procedure (SOP) document.

Read the transcript below and produce:

1. TOOLS AND MATERIALS
A list of every distinct tool, machine, vehicle, or material mentioned as being used in the task. Write each item in Japanese with a short, clear name (e.g. "フォークリフト", "ジャッキベース", "厚い鉄板"). Go through the whole transcript. Include the machine's parts and controls (levers, brakes, forks, chains, seat belts), safety devices fitted to the machine, communication equipment, documents the worker must carry or check, protective equipment, and the load or pallet being handled. Do NOT list concepts, activities, places, roles or ways of organising work (for example 点検, 地盤, 作業の役割, 指揮命令系統). Do not repeat duplicates.

2. SAFETY POINTS
A list of safety-relevant details mentioned or implied - protective equipment, hazards, warnings, prohibitions, or careful-handling instructions. Write each point in Japanese as a short sentence. If nothing safety-relevant is mentioned, write "- 記載なし" rather than inventing one.

Transcript:
---
{transcript}
---

Output in exactly this format, nothing else. Keep the two English section headings exactly as written below, but write the items in Japanese:

TOOLS AND MATERIALS
- item
- item

SAFETY POINTS
- item
- item
"""

if LANGUAGE == "Japanese":
    PROMPT_TEMPLATE = PROMPT_TEMPLATE_JA


def clean_text(text: str) -> str:
    text = re.sub(r"Speaker \d+ \(\d{2}:\d{2}\)", "", text)
    text = re.sub(r"\[\d+\.\d+s\s*->\s*\d+\.\d+s\]", "", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


NO_ITEMS = {"English": "None mentioned in transcript", "Japanese": "記載なし"}
NONE_MARKERS = ("None mentioned", "記載なし")
SAFETY_MIN_COVERAGE = 0.5
SEGMENT_WINDOW = 3

_TIMESTAMP_MARKERS = r"Speaker \d+ \(\d{2}:\d{2}\)|\[\d+\.\d+s\s*->\s*\d+\.\d+s\]"


def _normalize(text):
    return re.sub(r"[\s、。,.!！?？「」『』（）()・\[\]\-–—:：]", "", text).lower()


def split_segments(raw_transcript):
    """The transcript's spoken segments, normalized for comparison."""
    parts = [_normalize(p) for p in re.split(_TIMESTAMP_MARKERS, raw_transcript)]
    return [p for p in parts if p]


def tool_is_grounded(item, transcript_normalized):
    """A tool or material must be named in the transcript (Japanese only). A short item must appear
    exactly. A longer one may be spelled a little differently by the speech recognition, so any three
    characters of it appearing is enough (for example フォークリフト when only リフトレバー is spoken)."""
    item = _normalize(item)
    if item in transcript_normalized:
        return True
    return len(item) > 3 and any(item[i:i + 3] in transcript_normalized for i in range(len(item) - 2))


def sentence_coverage(sentence, segments):
    """How much of the sentence is wording found together in the transcript, in 0..1. Uses runs of
    two or more characters, in a window of a few neighbouring segments, so a safety point that is a
    paraphrase of the speech still scores high and an invented one does not."""
    target = _normalize(sentence)
    if not target:
        return 0.0
    best = 0.0
    for i in range(len(segments)):
        window = "".join(segments[i:i + SEGMENT_WINDOW])
        blocks = difflib.SequenceMatcher(None, target, window, autojunk=False).get_matching_blocks()
        best = max(best, sum(b.size for b in blocks if b.size >= 2) / len(target))
    return best


# A list item that is only a word for "none" is the model saying the list is empty, not an item. The
# model sometimes writes 无 (Chinese for "none"), which becomes 無 after the kanji repair.
NONE_ITEMS = {"none", "なし", "無し", "無", "无", "特になし", "該当なし"}


# The model sometimes writes "none stated" after a real item ("チルトレバーを使用しないでください - 記載なし"). Such a line used
# to be dropped as "nothing found", which lost the rule; now only the tag is cut off.
NONE_TAG = re.compile(r"(?<=\S)\s*[-–—:：(（]+\s*(?:記載なし|None mentioned(?: in (?:the )?transcript)?)[)）.。]*\s*$")


def parse_sections(result):
    tools_match = re.search(r"TOOLS AND MATERIALS\s*(.*?)\s*SAFETY POINTS", result, re.DOTALL)
    safety_match = re.search(r"SAFETY POINTS\s*(.*)", result, re.DOTALL)

    def split(m):
        items = [NONE_TAG.sub("", l.strip().lstrip("-").strip()) for l in m.group(1).split("\n")] if m else []
        return [item for item in items if item and _normalize(item) not in NONE_ITEMS]

    return split(tools_match), split(safety_match)


def ground_result(result, raw_transcript):
    """Japanese only. Drop tools the transcript never names (the model invents some), and mark safety
    points the transcript only weakly supports with 要確認 instead of deleting them: wrongly deleting
    a real safety rule is worse than asking a reviewer to look at one. Returns the cleaned text in
    the usual format and a log of what was changed."""
    tools, safety = parse_sections(result)
    segments = split_segments(raw_transcript)
    transcript_normalized = "".join(segments)

    changes = []
    kept_tools = []
    for item in tools:
        if tool_is_grounded(item, transcript_normalized):
            kept_tools.append(item)
        else:
            changes.append(f"TOOL removed, not in the transcript: {item}")
    kept_safety = []
    for item in safety:
        if any(marker in item for marker in NONE_MARKERS):
            continue
        coverage = sentence_coverage(item, segments)
        if coverage >= SAFETY_MIN_COVERAGE:
            kept_safety.append(item)
        else:
            kept_safety.append(f"{item}（要確認）")
            changes.append(f"SAFETY marked 要確認, weak support in the transcript ({coverage:.0%}): {item}")

    lines = ["TOOLS AND MATERIALS"] + [f"- {t}" for t in kept_tools]
    lines += ["", "SAFETY POINTS"] + [f"- {s}" for s in (kept_safety or [NO_ITEMS[LANGUAGE]])]
    return "\n".join(lines), changes


JA_TOOL_VOCAB_PATH = config.reference_path("Japanese", "tool_vocabulary.txt")
JA_ASR_CORRECTIONS_PATH = config.reference_path("Japanese", "asr_corrections.txt")


def _data_lines(path):
    if not os.path.exists(path):
        return []
    with open(path, "r", encoding="utf-8") as f:
        return [l.strip() for l in f if l.strip() and not l.startswith("#")]


def apply_asr_corrections(text, path=JA_ASR_CORRECTIONS_PATH):
    """Fix known speech-recognition errors (Japanese) before extraction. Returns text and a log."""
    log = []
    for line in _data_lines(path):
        wrong, _, right = line.partition("->")
        wrong, right = wrong.strip(), right.strip()
        count = text.count(wrong)
        if wrong and right and count:
            text = text.replace(wrong, right)
            log.append(f"CORRECTED {count}x: {wrong} -> {right}")
    return text, log


def load_tool_vocabulary(path=JA_TOOL_VOCAB_PATH):
    """[(name, [variants])] from 'Name' or 'Name: variant, variant' lines."""
    entries = []
    for line in _data_lines(path):
        name, sep, variants = line.partition(":")
        name = name.strip()
        entries.append((name, [v.strip() for v in variants.split(",") if v.strip()] if sep else [name]))
    return entries


def vocabulary_tools(transcript, entries):
    """Equipment names that are actually spoken. Longer names are matched first and taken out of the
    text, so ジャッキ inside ジャッキベース, or 鉄板 inside 敷鉄板, is not counted again."""
    text = _normalize(transcript)
    found = []
    variants = sorted(((v, name) for name, vs in entries for v in vs), key=lambda x: -len(x[0]))
    for variant, name in variants:
        key = _normalize(variant)
        if key and key in text:
            text = text.replace(key, "|")
            found.append((name, variant))
    return found


def add_vocabulary_tools(result, transcript):
    """Japanese: add equipment from the vocabulary list that is spoken but missing from the model's
    tools list. Every added item is in the transcript, so none is invented."""
    tools, safety = parse_sections(result)
    have = [_normalize(t) for t in tools]
    added = []
    def same_item(k, h):
        # one name inside the other counts only for names of two or more characters: a stray one-character
        # item such as 無 must not hide 無線
        return k == h or (min(len(k), len(h)) >= 2 and (k in h or h in k))

    for name, variant in vocabulary_tools(transcript, load_tool_vocabulary()):
        keys = [_normalize(re.sub(r"（.*?）", "", name)), _normalize(variant)]
        if name in tools or any(same_item(k, h) for k in keys for h in have if h and k):
            continue
        tools.append(name)
        have.extend(keys)
        added.append(f"TOOL added from the vocabulary list: {name} (said as {variant})")
    lines = ["TOOLS AND MATERIALS"] + [f"- {t}" for t in tools]
    lines += ["", "SAFETY POINTS"] + [f"- {s}" for s in (safety or [NO_ITEMS[LANGUAGE]])]
    return "\n".join(lines), added


def _vocabulary_keys(entries):
    """Every vocabulary name and variant, normalized, mapped to its name."""
    keys = {}
    for name, variants in entries:
        for v in [name, re.sub(r"（.*?）", "", name)] + variants:
            if _normalize(v):
                keys[_normalize(v)] = name
    return keys


_KANA_NOISE = re.compile(r"^[ぁ-んァ-ンー]{1,2}$")


def canonical_tool_names(tools, entries):
    """Japanese: a tool that is a known equipment name with one or two extra kana stuck to it is the
    known name misheard by the speech recognition (スキ鉄板 for 敷き鉄板). Such an item is replaced
    with the vocabulary name, so it is not listed a second time under its right name. Longer additions
    (クレーンのフック, 厚い鉄板) are left as they are: they name something more specific."""
    keys = _vocabulary_keys(entries)
    variants = sorted(keys, key=len, reverse=True)
    result, log = [], []
    for item in tools:
        key = _normalize(item)
        if key in keys:
            result.append(item)
            continue
        name = None
        for v in variants:
            if len(v) >= 2 and v in key:
                rest = key.replace(v, "", 1)
                if _KANA_NOISE.match(rest) and (key.startswith(rest) or key.endswith(rest)):
                    name = keys[v]
                break  # only the longest known name inside the item is considered
        if name:
            result.append(name)
            log.append(f"TOOL renamed, misheard spelling of a known name: {item} -> {name}")
        else:
            result.append(item)
    return result, log


JA_NOT_TOOL_WORDS_PATH = config.reference_path("Japanese", "not_tool_words.txt")

# Asked in Japanese, one item at a time, as a choice of category: on 24 labelled items from jap_01-03 this
# was right on every item outside the vocabulary list. A YES/NO question in English was right on 18 of 24,
# and asking about all items in one call gave answers that changed with the other items in the list.
OBJECT_CHECK_PROMPT = """建設・工場の安全教育ビデオから作ったSOPの「使用工具・材料」リストを確認しています。リストは音声認識の文字起こしから作られたので、聞き間違いの言葉や、物ではない言葉が入っていることがあります。

次の語を、下のどれか一つに分類してください。

A: 物（道具、機械、車両、機械の部品や操作レバー、装置、材料、保護具、無線、携帯する書類やカード、運ぶ荷物やパレット、床の白線や台など）
B: 場所・地面（地盤、地面、現場など）
C: 状態（水平、安定など）
D: 動作・点検・作業のやり方（点検、確認、合図など）
E: 人・役割（オペレーター、作業員、合図者など）
F: 意味が通じない言葉（音声認識の誤り）

語: {item}
文字起こしの該当箇所: 「{context}」

答えはアルファベット一文字だけ（A〜F）。"""
OBJECT_CATEGORIES = {"B": "a place or the ground", "C": "a state", "D": "an action or way of working",
                     "E": "a person or role", "F": "a word that does not make sense (misheard)"}


def _context_line(item, raw_transcript):
    """The first transcript line that contains the item (or its first three characters)."""
    key = _normalize(item)
    for line in raw_transcript.split("\n"):
        text = re.sub(_TIMESTAMP_MARKERS, "", line).strip()
        normalized = _normalize(text)
        if normalized and (key in normalized or (len(key) >= 3 and key[:3] in normalized)):
            return text
    return "(not found in the transcript)"


def not_tool_word(item, words):
    """The listed word the item is or ends with (地盤, 木の水平 -> 水平), or None."""
    key = _normalize(item)
    for word in sorted(words, key=len, reverse=True):
        w = _normalize(word)
        if w and key.endswith(w):
            return word
    return None


def _object_category(item, context):
    """The model's category letter (A-F) for one item, or None when the call fails or the answer is unclear."""
    payload = {
        "model": MODEL,
        "prompt": OBJECT_CHECK_PROMPT.format(item=item, context=context),
        "stream": False,
        "options": {"num_predict": 5, "num_ctx": 2048, "temperature": 0, "seed": 7},
    }
    try:
        response = requests.post(OLLAMA_URL, json=payload, timeout=REQUEST_TIMEOUT_SECONDS)
        response.raise_for_status()
        match = re.search(r"[A-F]", response.json().get("response", "").upper())
    except (requests.exceptions.RequestException, ValueError):
        return None
    return match.group() if match else None


def check_tools_are_objects(tools, raw_transcript, entries):
    """Japanese: drop items that are not physical objects (地盤, 木の水平, misheard words like シリアル).
    Items from the equipment vocabulary are trusted and never removed. The rest are removed when they
    end with a word from not_tool_words.txt, or when the model puts them in a category other than
    'object'. An item the model gives no clear answer for is kept: a reviewer can delete a wrong tool,
    but cannot see one that was removed. Every removal is logged. Returns the kept tools and a log."""
    keys = _vocabulary_keys(entries)
    words = _data_lines(JA_NOT_TOOL_WORDS_PATH)
    kept, log = [], []
    for item in tools:
        if _normalize(item) in keys:
            kept.append(item)
            continue
        word = not_tool_word(item, words)
        if word:
            log.append(f"TOOL removed, not a physical object (ends with {word}): {item}")
            continue
        category = _object_category(item, _context_line(item, raw_transcript))
        if category in OBJECT_CATEGORIES:
            log.append(f"TOOL removed, not a physical object ({OBJECT_CATEGORIES[category]}): {item}")
            continue
        if category is None:
            log.append(f"TOOL kept, no clear answer from the object check: {item}")
        kept.append(item)
    return kept, log


def _list_key(item):
    return _normalize(re.sub(r"（.*?）|\(.*?\)", "", item)) or _normalize(item)


def remove_duplicates(items):
    """Items in order, without repeats (same text ignoring spaces, punctuation and a reading in
    brackets). Returns the list and the repeats that were removed."""
    kept, seen, removed = [], set(), []
    for item in items:
        key = _list_key(item)
        if key in seen:
            removed.append(item)
        else:
            seen.add(key)
            kept.append(item)
    return kept, removed


def finish_japanese_lists(result, raw_transcript, entries):
    """Japanese, last step: rename misheard equipment names, drop items that are not objects, remove
    repeats, and mark any item that still has a Chinese character with 要確認. Returns text and a log."""
    from japanese_text import non_japanese_characters, to_japanese_kanji

    tools, safety = parse_sections(result)
    tools = [to_japanese_kanji(t) for t in tools]
    safety = [to_japanese_kanji(s) for s in safety if not any(m in s for m in NONE_MARKERS)]
    tools, log = canonical_tool_names(tools, entries)
    tools, object_log = check_tools_are_objects(tools, raw_transcript, entries)
    log += object_log
    tools, repeated = remove_duplicates(tools)
    log += [f"TOOL removed, listed twice: {t}" for t in repeated]
    safety, repeated = remove_duplicates(safety)
    log += [f"SAFETY removed, listed twice: {s}" for s in repeated]

    def flag_chinese(items, kind):
        out = []
        for item in items:
            bad = non_japanese_characters(item)
            if bad and "要確認" not in item:
                log.append(f"{kind} marked 要確認, Chinese character(s) {''.join(bad)} left: {item}")
                item = f"{item}（要確認）"
            out.append(item)
        return out

    tools, safety = flag_chinese(tools, "TOOL"), flag_chinese(safety, "SAFETY")
    lines = ["TOOLS AND MATERIALS"] + [f"- {t}" for t in tools]
    lines += ["", "SAFETY POINTS"] + [f"- {s}" for s in (safety or [NO_ITEMS["Japanese"]])]
    return "\n".join(lines), log


# Task 5, change 6. The model lists the rules as safety points (they are already the steps) and leaves out the
# warnings about what can go wrong, which are most of the reference safety points. These words mark a hazard or
# a consequence in Japanese safety speech. Sentences that contain one are added from the transcript itself, so
# nothing is invented: on jap_01-03 this raised the safety points found from 6 to 13 of 20.
HAZARD_WORDS = re.compile(r"恐れ|危険|事故|災害|転倒|破損|感電|墜落|落下|挟まれ|巻き込|怪我|けが|崩れ|割れ|潜り込|"
                          r"取り消し|当たり|当たる|働きません|働かない")
HAZARD_SHORT = 15            # a hit shorter than this is a fragment: the segment before it is added for context
# the segment before a hit is also added when it runs on into the hit (ends in a joining form: 〜と, 〜ば, 〜て, 〜り)
RUNS_ON = re.compile(r"(と|ば|て|で|り|が|ので|から|、)$")
HAZARD_SAME_AS = 0.7         # an existing safety point this alike already covers the warning


def transcript_segments(raw_transcript):
    return [(float(a), text.strip()) for a, _b, text in
            re.findall(r"\[(\d+\.?\d*)s\s*->\s*(\d+\.?\d*)s\]\s*(.*)", raw_transcript)]


def add_hazard_warnings(result, raw_transcript, video=None):
    """Japanese: add the transcript's hazard warnings (HAZARD_WORDS) that the safety list does not already
    cover. A warning whose speech the two recognisers disagree on is marked 要確認. Returns text and a log."""
    tools, safety = parse_sections(result)
    safety = [s for s in safety if not any(m in s for m in NONE_MARKERS)]
    disputed = set()
    if video:
        import app_core
        disputed = {round(s["start"], 1) for s in app_core.asr_check(video)}
    segments = transcript_segments(raw_transcript)
    log = []
    for i, (start, text) in enumerate(segments):
        if not HAZARD_WORDS.search(text) or "%" in text:      # a statistic (死亡災害は約32%) is not a warning
            continue
        used = [(start, text)]
        previous = segments[i - 1] if i else None
        if previous and (len(_normalize(text)) < HAZARD_SHORT or RUNS_ON.search(previous[1].rstrip())):
            used.insert(0, previous)
        warning = "、".join(t.rstrip("。、") for _, t in used) + "。"
        key = _normalize(warning)
        if any(difflib.SequenceMatcher(None, key, _normalize(s), autojunk=False).ratio() >= HAZARD_SAME_AS
               or _normalize(text) in _normalize(s) for s in safety):
            continue
        if any(round(t, 1) in disputed for t, _ in used):
            warning += "（要確認）"
        safety.append(warning)
        log.append(f"SAFETY added from the transcript (hazard warning at {start:.1f}s): {warning}")
    lines = ["TOOLS AND MATERIALS"] + [f"- {t}" for t in tools]
    lines += ["", "SAFETY POINTS"] + [f"- {s}" for s in (safety or [NO_ITEMS["Japanese"]])]
    return "\n".join(lines), log


PART_CHARS = 2500


def split_into_parts(text, size=PART_CHARS):
    """Split at sentence ends into parts of about `size` characters."""
    sentences = re.split(r"(?<=[.!?])\s+", text)
    parts, current = [], ""
    for sentence in sentences:
        if current and len(current) + len(sentence) > size:
            parts.append(current)
            current = ""
        current = f"{current} {sentence}".strip()
    if current:
        if parts and len(current) < size // 4:
            parts[-1] = f"{parts[-1]} {current}"
        else:
            parts.append(current)
    return parts


def _item_key(item):
    return re.sub(r"[^a-z0-9]", "", item.lower().rstrip("s"))


def merge_results(results):
    """Join the lists from several parts, dropping repeats (same name ignoring case, spaces and a plural s)."""
    tools, safety, seen_tools, seen_safety = [], [], set(), set()
    for result in results:
        part_tools, part_safety = parse_sections(result)
        for item in part_tools:
            if item and _item_key(item) not in seen_tools:
                seen_tools.add(_item_key(item))
                tools.append(item)
        for item in part_safety:
            if item and not any(marker in item for marker in NONE_MARKERS) and _item_key(item) not in seen_safety:
                seen_safety.add(_item_key(item))
                safety.append(item)
    return "\n".join(["TOOLS AND MATERIALS"] + [f"- {t}" for t in tools] + ["", "SAFETY POINTS"]
                     + [f"- {s}" for s in (safety or [NO_ITEMS["English"]])])


def extract_tools_safety(transcript_text: str) -> str:
    prompt = PROMPT_TEMPLATE.format(transcript=transcript_text)

    payload = {
        "model": MODEL,
        "prompt": prompt,
        "stream": False,
        # num_ctx: Ollama's default context is too small for a 10-minute English transcript,
        # so the start of the transcript was cut off before the model saw it.
        "options": {
            "num_predict": 1000,
            "num_ctx": 8192,
            "temperature": 0.1,
            "seed": 7
        }
    }

    last_error = None
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            response = requests.post(OLLAMA_URL, json=payload, timeout=REQUEST_TIMEOUT_SECONDS)
            response.raise_for_status()
            return response.json().get("response", "").strip()
        except (requests.exceptions.RequestException, ValueError) as e:
            last_error = e
            print(f"    WARNING: Ollama call failed [attempt {attempt}/{MAX_ATTEMPTS}]: {e}")
            if attempt < MAX_ATTEMPTS:
                time.sleep(RETRY_BACKOFF_SECONDS)
    raise last_error


if __name__ == "__main__":
    with open(TRANSCRIPT_PATH, "r", encoding="utf-8") as f:
        raw_transcript = f.read()

    corrections = []
    if LANGUAGE == "Japanese":
        raw_transcript, corrections = apply_asr_corrections(raw_transcript)
        for c in corrections:
            print(f"  {c}")

    transcript = clean_text(raw_transcript)

    if LANGUAGE == "English":
        # The model misses items in a long transcript (glue said once in a 10-minute video), so English
        # is read in parts of about 2500 characters and the lists are merged.
        parts = split_into_parts(transcript)
        print(f"Sending transcript ({len(transcript)} characters) to {MODEL} in {len(parts)} part(s)...")
        results = []
        for i, part in enumerate(parts, 1):
            print(f"  Part {i}/{len(parts)}...")
            results.append(extract_tools_safety(part))
        result = merge_results(results)
    else:
        print(f"Sending transcript ({len(transcript)} characters) to {MODEL}...")
        result = extract_tools_safety(transcript)

    if LANGUAGE == "Japanese":
        raw_path = OUTPUT_PATH.replace("_tools_safety.txt", "_tools_safety_raw.txt")
        with open(raw_path, "w", encoding="utf-8") as f:
            f.write(result)
        # The model sometimes writes Simplified Chinese characters (过負荷, 无線, 强风). Repair them first, so
        # the checks below compare Japanese with Japanese: before this, 无線 failed the transcript check
        # and 过負荷防止装置 was not seen as the same item as 過負荷防止装置 and was listed twice.
        from japanese_text import to_japanese_kanji

        repaired = to_japanese_kanji(result)
        kanji_log = [f"KANJI repaired: {a} -> {b}" for a, b in zip(result.split("\n"), repaired.split("\n")) if a != b]
        result = repaired
        result, changes = ground_result(result, raw_transcript)
        result, added = add_vocabulary_tools(result, raw_transcript)
        result, finished = finish_japanese_lists(result, raw_transcript, load_tool_vocabulary())
        result, hazards = add_hazard_warnings(result, raw_transcript, VIDEO_NAME)
        changes = corrections + kanji_log + changes + added + finished + hazards
        log_path = OUTPUT_PATH.replace("_tools_safety.txt", "_grounding_log.txt")
        with open(log_path, "w", encoding="utf-8") as f:
            f.write("\n".join(changes) if changes else "No changes: every tool and safety point is supported.")
        print(f"Checked the lists against the transcript: {len(changes)} change(s)")
        for change in changes:
            print(f"  {change}")
        print(f"Unfiltered model output: {raw_path}\nChange log: {log_path}")
    else:
        # English: flag safety points that say the opposite of the speech ("Do not attend training" when the
        # video says "be sure to attend training"). Flagged, never deleted.
        from polarity_check import conflicts
        tools, safety = parse_sections(result)
        flagged = dict(conflicts(safety, raw_transcript))
        if flagged:
            safety = [f"{s} (please verify: the video seems to say the opposite)" if s in flagged else s for s in safety]
            result = "\n".join(["TOOLS AND MATERIALS"] + [f"- {t}" for t in tools] + ["", "SAFETY POINTS"]
                               + [f"- {s}" for s in safety])
        log_path = OUTPUT_PATH.replace("_tools_safety.txt", "_polarity_log.txt")
        with open(log_path, "w", encoding="utf-8") as f:
            f.write("\n\n".join(f"FLAGGED: {item}\nTRANSCRIPT: {sentence}" for item, sentence in flagged.items())
                    or "No safety point contradicts the transcript.")
        print(f"Checked safety points for reversed meaning: {len(flagged)} flagged ({log_path})")

    print("\n" + "=" * 60)
    print("TOOLS AND SAFETY EXTRACTION")
    print("=" * 60)
    print(result)
    print("=" * 60)

    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        f.write(result)

    print(f"\nSaved to: {OUTPUT_PATH}")