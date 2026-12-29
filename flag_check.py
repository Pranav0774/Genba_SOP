import json
import os
import re
import sys

from rapidfuzz.distance import Levenshtein

sys.stdout.reconfigure(encoding="utf-8")

import config
import app_core as core
from asr_metrics import normalize

VIDEOS = ["jap_01", "jap_02", "jap_03"]
JA = config.reference_path("Japanese")
RESULTS = os.path.join(JA, "Results")
LABELS_PATH = os.path.join(RESULTS, "step_mistake_labels.json")
GAP = 1
TARGET = 0.70

NOTE_MARKERS = ["続く", "提供文", "正確な", "言い回し", "実演", "画面字幕", "採用", "確認呼称", "語尾", "助詞", "回数",
                "候補", "順番", "認識結果", "実際の発話", "復元", "補完", "前置き", "要確認", "不明"]
EXTRA_NOTE_MARKERS = ["未確定", "画面", "有無", "発話", "についての説明", "可能性", "旨", "語句", "揺れがある",
                      "置き換え", "移動を含む"]
UNKNOWN_SPEECH = ["未確定", "復元できて"]
SAME_SPELLING = [("パーセント", "%"), ("センチメートル", "cm"), ("センチ", "cm")] + \
                [(k, str(i)) for i, k in enumerate("一二三四五六七八九", 1)] + [("十", "10")]
GT_LINE = re.compile(r"^\[(\d{1,2}):(\d{2})(?:\s*[–\-~]\s*\d{1,2}:\d{2})?\]\s*(.*)$")
SEGMENT_LINE = re.compile(r"^\[(\d+(?:\.\d+)?)s\s*->\s*(\d+(?:\.\d+)?)s\]\s*(.*)$")


def norm(text):
    text = normalize(text)
    for a, b in SAME_SPELLING:
        text = text.replace(normalize(a), b)
    return text


def _pick_alternative(token, machine):
    options = [o.rstrip("。").removesuffix("等") for o in token.split("／")]
    return next((o for o in options if o and norm(o) in machine), options[0])


def read_ground_truth(video, strict=True, machine=""):
    markers = NOTE_MARKERS + (EXTRA_NOTE_MARKERS if strict else [])
    raw_lines = []
    path = os.path.join(JA, "Ground_Truth", f"{video}_ground_truth.txt")
    with open(path, encoding="utf-8") as f:
        for raw in f:
            m = GT_LINE.match(raw.strip())
            if m:
                raw_lines.append((int(m.group(1)) * 60 + int(m.group(2)), m.group(3)))

    lines, removed, unknown = [], 0, []
    for i, (t, text) in enumerate(raw_lines):
        if any(word in text for word in UNKNOWN_SPEECH):
            unknown.append((t - 5, raw_lines[i + 1][0] if i + 1 < len(raw_lines) else t + 30))
        for note in re.findall(r"\[[^\]]*\]", text):
            if "要確認" in note or "終了部分" in note:
                text = text.replace(note, "")
                removed += 1
        if strict:
            text = re.sub(r"\S*／\S*", lambda m: _pick_alternative(m.group(0), machine), text)
        kept = []
        for sentence in re.findall(r"[^。]+。?", text):
            if any(marker in sentence for marker in markers):
                removed += 1
            else:
                kept.append(sentence)
        text = "".join(kept).strip()
        if text:
            lines.append((t, text))
    return lines, removed, unknown


def read_segments(video):
    segments = []
    with open(config.transcript_path(video, "Japanese"), encoding="utf-8") as f:
        for raw in f:
            m = SEGMENT_LINE.match(raw.strip())
            if m:
                segments.append((float(m.group(1)), float(m.group(2)), m.group(3)))
    return segments


def flagged_steps(video):
    steps = core.parse_steps_file(core.paths(video)["steps"], "Japanese")
    for step in steps:
        step["reasons"] = ["model [UNCLEAR]"] if step["unclear"] else []
    for segment in core.asr_check(video):
        owner = core.step_at(steps, segment["start"])
        if owner is not None and "recognisers disagree" not in owner["reasons"]:
            owner["reasons"].append("recognisers disagree")
    for step in steps:
        step["marked"] = bool(step["reasons"])
    return steps


def transcript_mistakes(gt_lines, segments):
    ref, ref_time = "", []
    for t, text in gt_lines:
        n = norm(text)
        ref += n
        ref_time += [t] * len(n)
    hyp, hyp_time = "", []
    for start, _end, text in segments:
        n = norm(text)
        hyp += n
        hyp_time += [start] * len(n)

    blocks = [op for op in Levenshtein.opcodes(ref, hyp)]
    mistakes, current = [], None
    for op in blocks:
        if op.tag == "equal":
            if current and op.src_end - op.src_start > GAP:
                mistakes.append(current)
                current = None
            elif current:
                current["ref_end"], current["hyp_end"] = op.src_end, op.dest_end
            continue
        if current is None:
            current = {"ref_start": op.src_start, "hyp_start": op.dest_start}
        current["ref_end"], current["hyp_end"] = op.src_end, op.dest_end
    if current:
        mistakes.append(current)

    for m in mistakes:
        m["correct"] = ref[m["ref_start"]:m["ref_end"]]
        m["heard"] = hyp[m["hyp_start"]:m["hyp_end"]]
        j = min(m["hyp_start"], len(hyp_time) - 1)
        m["time"] = hyp_time[j] if hyp_time else 0.0
        m["gt_time"] = ref_time[min(m["ref_start"], len(ref_time) - 1)] if ref_time else 0.0
    return mistakes, len(ref)


def worksheet(video, steps, gt_lines, segments):
    out = [f"===== {video} ====="]
    for i, step in enumerate(steps):
        nxt = steps[i + 1]["ts"] if i + 1 < len(steps) else step["ts"] + 30
        gt = [f"    [{t // 60:02d}:{t % 60:02d}] {text}" for t, text in gt_lines if step["ts"] - 8 <= t <= nxt + 2]
        asr = [f"    [{s:.1f}s] {text}" for s, _e, text in segments if step["ts"] - 3 <= s <= nxt]
        out.append(f"step {i + 1} [{step['ts']:.1f}s] {'要確認 (' + ', '.join(step['reasons']) + ')' if step['marked'] else ''}")
        out.append(f"  STEP : {step['text']}")
        out.append("  CORRECT:")
        out += gt or ["    (none near this time)"]
        out.append("  MACHINE:")
        out += asr or ["    (none)"]
        out.append("")
    return out


def pct(a, b):
    return f"{a / b:.0%}" if b else "n/a"


def main():
    write_sheet = "--worksheet" in sys.argv
    labels = {}
    if os.path.exists(LABELS_PATH):
        with open(LABELS_PATH, encoding="utf-8") as f:
            labels = json.load(f)

    report, sheet = [], []
    totals = {"t_all": 0, "t_in": 0, "d_all": 0, "d_in": 0, "steps": 0, "marked": 0, "marked_ok": 0,
              "by_reason": {}}
    rows_t, rows_d, rows_m = [], [], []
    detail = []

    for video in VIDEOS:
        segments = read_segments(video)
        machine = "".join(norm(text) for _s, _e, text in segments)
        gt_lines, notes_removed, unknown = read_ground_truth(video, machine=machine)
        steps = flagged_steps(video)
        if write_sheet:
            sheet += worksheet(video, steps, gt_lines, segments)

        found, ref_len = transcript_mistakes(gt_lines, segments)
        for m in found:
            m["unknown"] = any(a <= m["time"] < b for a, b in unknown)
        mistakes = [m for m in found if not m["unknown"]]
        inside = 0
        for m in found:
            owner = core.step_at(steps, m["time"])
            m["step"] = steps.index(owner) + 1 if owner else None
            m["marked"] = bool(owner and owner["marked"])
            inside += m["marked"] and not m["unknown"]
        rows_t.append(f"{video:8} {len(mistakes):>9} {inside:>13} {pct(inside, len(mistakes)):>6}"
                      f"   ({len(found) - len(mistakes)} left out: speech not known)")
        totals["t_all"] += len(mistakes)
        totals["t_in"] += inside

        video_labels = labels.get(video, {})
        unjudged = labels.get("_unknown", {}).get(video, {})
        d_all = d_in = d_model = 0
        for i, step in enumerate(steps):
            items = video_labels.get(str(i + 1), [])
            d_all += len(items)
            d_in += len(items) if step["marked"] else 0
            d_model += len(items) if "model [UNCLEAR]" in step["reasons"] else 0
            for item in items:
                detail.append(f"  {video} step {i + 1:>2} {'[要確認]' if step['marked'] else '[no mark]':10} {item}")
        marked = [i for i, s in enumerate(steps) if s["marked"] and str(i + 1) not in unjudged]
        marked_ok = sum(1 for i in marked if video_labels.get(str(i + 1)))
        for i in marked:
            for reason in steps[i]["reasons"]:
                r = totals["by_reason"].setdefault(reason, [0, 0])
                r[0] += 1
                r[1] += bool(video_labels.get(str(i + 1)))
        rows_d.append(f"{video:8} {d_all:>9} {d_in:>13} {pct(d_in, d_all):>6} {d_model:>20} {pct(d_model, d_all):>6}")
        rows_m.append(f"{video:8} {len(steps):>5} {len(marked):>6} {pct(len(marked), len(steps)):>6} "
                      f"{marked_ok:>12} {len(marked) - marked_ok:>12} {len(unjudged):>11}")
        totals["d_all"] += d_all
        totals["d_in"] += d_in
        totals["d_model"] = totals.get("d_model", 0) + d_model
        totals["steps"] += len(steps)
        totals["marked"] += len(marked)
        totals["marked_ok"] += marked_ok
        totals["unjudged"] = totals.get("unjudged", 0) + len(unjudged)

        detail_t = [f"  {video} {m['time']:6.1f}s step {m['step'] or '-':>2} {'[left out]' if m['unknown'] else '[要確認]' if m['marked'] else '[no mark]':10} "
                    f"correct '{m['correct']}' -> machine '{m['heard']}'" for m in found]
        report_extra = [f"{video}: {notes_removed} reviewer notes removed from the correct transcript, "
                        f"{ref_len} characters compared"] + detail_t
        report.append("\n".join(report_extra))

    t = totals
    head = [
        "KPI A15 — are the 要確認 marks useful?  (target: 70% or more of real mistakes inside a mark)",
        "Correct transcripts are PROVISIONAL: not yet checked by a Japanese reviewer.",
        "",
        "1. Mistakes in the DOCUMENT's steps (checked against the correct transcript)",
        "   'inside a mark' = the marks the review app shows (model [UNCLEAR] + recognisers disagree).",
        "   'model mark only' = the model's [UNCLEAR] marks alone (all a Word file from generate_sop_docx.py showed before Task 5).",
        f"{'video':8} {'mistakes':>9} {'inside a mark':>13} {'share':>6} {'inside model mark':>20} {'share':>6}",
        *rows_d,
        f"{'total':8} {t['d_all']:>9} {t['d_in']:>13} {pct(t['d_in'], t['d_all']):>6} {t['d_model']:>20} "
        f"{pct(t['d_model'], t['d_all']):>6}",
        "",
        "2. Every TRANSCRIPT mistake (automatic; includes spelling-only and ones that never reach the document)",
        f"{'video':8} {'mistakes':>9} {'inside a mark':>13} {'share':>6}",
        *rows_t,
        f"{'total':8} {t['t_all']:>9} {t['t_in']:>13} {pct(t['t_in'], t['t_all']):>6}",
        "",
        "3. How many steps are marked, and whether each mark points at a real mistake in the step",
        "   (marked steps that cannot be judged are left out of 'marked')",
        f"{'video':8} {'steps':>5} {'marked':>6} {'share':>6} {'has mistake':>12} {'false alarm':>12} {'not judged':>11}",
        *rows_m,
        f"{'total':8} {t['steps']:>5} {t['marked']:>6} {pct(t['marked'], t['steps']):>6} "
        f"{t['marked_ok']:>12} {t['marked'] - t['marked_ok']:>12} {t['unjudged']:>11}",
        "",
        "Marks by reason (a step can have both): marked steps / of them with a real mistake",
        *[f"  {reason}: {n} / {ok}" for reason, (n, ok) in sorted(t["by_reason"].items())],
        "",
        "Document mistakes, one per line:",
        *detail,
        "",
        "Transcript mistakes, one per line:",
    ]
    text = "\n".join(head + report)
    os.makedirs(RESULTS, exist_ok=True)
    with open(os.path.join(RESULTS, "flag_check.txt"), "w", encoding="utf-8") as f:
        f.write(text + "\n")
    print("\n".join(head[:head.index("Document mistakes, one per line:")]))
    if write_sheet:
        with open(os.path.join(RESULTS, "flag_check_worksheet.txt"), "w", encoding="utf-8") as f:
            f.write("\n".join(sheet) + "\n")
        print("Worksheet written:", os.path.join(RESULTS, "flag_check_worksheet.txt"))


if __name__ == "__main__":
    main()
