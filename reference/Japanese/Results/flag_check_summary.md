# Task 4b — are the 要確認 marks useful? (KPI A15)

Checked 27 Dec 2026 on jap_01, jap_02 and jap_03 (66 steps). Script: `flag_check.py`.
Full lists: `flag_check.txt`. Hand labels: `step_mistake_labels.json`. Worksheet: `flag_check_worksheet.txt`.

> **Update after Task 5 (27 Dec 2026): 89% (16 of 18), above the 70% target.** The rest of this page is the first
> check, on the older step files; numbers and step numbers below refer to those. `flag_check.txt` and
> `step_mistake_labels.json` now hold the new check.
>
> | Video | Real mistakes in the steps | Inside a 要確認 mark |
> |---|---|---|
> | jap_01 | 1 | 1 |
> | jap_02 | 3 | 2 |
> | jap_03 | 14 | 13 |
> | **Total** | **18** | **16 (89%)** |
>
> - 25 of 66 steps are marked; 11 marks point at no mistake.
> - Not marked: 木の水平 for 荷の水平 (jap_03 step 3) and 手を返し前 for 作業開始前 (jap_02 step 5).
> - Five jap_03 steps and one jap_01 step could not be judged, because the correct transcript does not know the speech.
> - Why it rose: "lost speech" segments are now marked, and known speech errors are corrected, so fewer mistakes are
>   left. The new steps were also judged a little more strictly.
> - Word files built from the command line now show the same marks as the app.

**Spec method (A15):** count the real mistakes that fall inside a 要確認 mark. Target: 70% or more.

**Caveat:** the correct transcripts are still provisional. A Japanese reviewer hasn't checked them yet, and they
carry reviewer notes, which are removed before comparing.

## Result: 55%, below the 70% target

Each document step was compared by hand with the correct transcript. A real mistake is a wrong word or a changed
meaning. A shortened step with the same meaning doesn't count. Three steps couldn't be judged, because the
correct transcript says the speech there isn't known. They are left out.

| Video | Real mistakes in the steps | Inside a 要確認 mark (review app) | Inside a mark (Word file from the command line) |
|---|---|---|---|
| jap_01 | 3 | 0 (0%) | 0 (0%) |
| jap_02 | 6 | 3 (50%) | 1 (17%) |
| jap_03 | 13 | 9 (69%) | 0 (0%) |
| **Total** | **22** | **12 (55%)** | **1 (5%)** |

- 20 of the 22 mistakes are speech-recognition errors carried into the step (タフ化防止装置 for 過負荷防止装置,
  火の水 for 荷の水平). 2 are the step-writing model changing the meaning (使用を避ける for 慎重な操作を).
- **Marks in the app:** 23 judged steps are marked, 35% of all steps. 11 of them contain a real mistake and 12
  are false alarms.
- **Marks by source:**
  - The second speech recogniser disagreeing (ReazonSpeech against large-v3) gives almost all the useful marks:
    10 of its 22 marked steps have a mistake.
  - The model's own [UNCLEAR] mark appeared only once (it was right).
- **Every transcript mistake, automatic count:** 66 of 101 (65%) fall inside a marked step. This includes
  spelling-only differences and errors that never reach the document. Kanji/digit numbers and
  パーセント/% are not counted.

## Why marks are missed

1. **jap_01 has no marks at all.** The two recognisers never disagree by 35% or more there. Its three mistakes
   (ジャッキレース, リーチ車, and a changed meaning) are all unmarked.
2. **"The second recogniser lost the speech" segments are never marked.** When ReazonSpeech returns much less
   text, `asr_compare.py` treats it as its own failure. That hides real errors such as 後ろシリアル (jap_03 step 6).
3. **Both recognisers make the same error.** For example, both heard チルトレバーで下ろします where the caption
   says リフトレバー (jap_03 step 12). A disagreement check can't catch this, and this one matters for safety.
4. **Word files built by `generate_sop_docx.py` on its own show only the model's [UNCLEAR] marks**, not the
   recogniser marks. Only Word files built from the review app have both. So the jap_02 and jap_03 Word files
   show 1 mark between them.

## What-if (not applied — for Task 5, with before/after numbers)

Same 22 mistakes, changing only the marking rule:

| Disagreement threshold | Mark "lost speech" segments | Mistakes inside a mark | Marked steps | False alarms |
|---|---|---|---|---|
| 0.35 (current) | no (current) | 12/22 (55%) | 23 | 12 |
| 0.35 | yes | 14/22 (64%) | 25 | 12 |
| 0.30 | yes | 15/22 (68%) | 29 | 15 |
| 0.20 | yes | 17/22 (77%) | 35 | 20 |

Marking "lost speech" segments adds 2 caught mistakes and no new false alarms. Reaching 70% also needs a lower
threshold. At 0.20, more than half of all steps would be marked, so a mark would mean little. With only 22
mistakes, these thresholds are fitted to this small set and should be confirmed on more videos.
