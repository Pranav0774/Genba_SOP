# Task 5 — accuracy changes, with before and after numbers

Every change tried is recorded here, including the ones that didn't help.
Machine: this laptop, CPU only (Intel Iris Xe, no NVIDIA GPU, 16 GB RAM), Ollama with qwen2.5:7b-instruct.

## How the numbers are measured

- **A3 Steps found** (target 80%): reference steps (`reference/*/Reference_SOPs/*_reference.md`) found in
  the generated steps, compared by hand. A reference step counts as found when a generated step carries its
  main action. The score is the average over the 8 videos (eng_01–05, jap_01–03).
- **A5 Tools and safety found** (target 70%): reference tools and safety points found in the generated lists,
  by hand. Average over the 8 videos.
- **A15 要確認 marks** (target 70%): real mistakes in the document's steps that are inside a 要確認 mark
  (`flag_check.py`, hand labels in `reference/Japanese/Results/step_mistake_labels.json`). Japanese only.

## Starting point ("before")

| KPI | Before | Notes |
|---|---|---|
| A3 Steps found | 67% | Same step files as the hand scores in `Final_Scores_A3_A4_A5.md`. The step files were replaced at the end of Task 5. |
| A5 Tools and safety | 66% | 63% in the report. Task 1 changed the Japanese lists, so those were re-scored on 27 Dec. |
| A15 要確認 marks | 55% | Task 4b. Word files built by `generate_sop_docx.py`: 5%. |

A5 re-score of the Japanese lists after Task 1 (English lists unchanged):

| Video | Tools | Safety | A5 | Was |
|---|---|---|---|---|
| jap_01 | 6/7 (missing 高所作業車) | 3/6 (soft ground, concrete/asphalt, rentals without insulation) | 69% | 54% |
| jap_02 | 9/10 (missing 定格総荷重表) | 0/6 (the list repeats the rules, none of the hazard warnings) | 56% | 63% |
| jap_03 | 8/12 (missing 荷, 台, 白線, チェーン) | 3/8 (load level, never use the tilt lever, engine off and get off backwards) | 55% | 40% |

A5 average: (100 + 81 + 44 + 50 + 74 + 69 + 56 + 55) / 8 = 66%.

## Changes

### Change 1 — Word files get the speech-recogniser marks (A15)

`generate_sop_docx.py` showed only the model's own [UNCLEAR] marks. It now also marks the steps where the two
speech recognisers disagree, as the review app does.

| | Before | After |
|---|---|---|
| A15, Word file | 5% (1/22) | 64% (with change 2) |
| Marks in the Word files, jap_01 / jap_02 / jap_03 | 0 / 1 / 0 | 0 / 4 / 22 |

### Change 2 — mark segments where the second recogniser "lost the speech" (A15)

When ReazonSpeech returned much less text than large-v3, the segment was never marked. It is now marked when
the disagreement is 35% or more, like any other segment (`app_core.asr_check`, `asr_compare.py`).

| | Before | After |
|---|---|---|
| A15 (review app) | 55% (12/22) | **64% (14/22)** |
| Marked steps / false alarms | 23 / 12 | 25 / 12 |

Kept: 2 more mistakes caught and no new false alarms. Not tried: lowering the threshold. Reaching 70% needs
0.20, where more than half of all steps would be marked (see `flag_check_summary.md`).

### Baseline run on this laptop (for comparison, not a change)

step_split on jap_02 with today's code: **16/23 steps found (70%)**. The committed file, made on the old laptop
with the same code and seed, scored 74%. One run can move by a step or so between machines.
Most missing steps are lost while the model reads a chunk (指揮命令系統, 立場ごとの注意点, 見える位置で合図, 復唱,
共づり, つり荷走行 never reach the draft). The clean-up pass removed one more (オペレーター側に立つ).
Run time: about 15 minutes, with under 1 GB of memory free.

### Change 3 — Japanese steps: chunks of 12 segments instead of 24, no "2 to 8 steps" hint (A3) — REJECTED

| Video | Before | After |
|---|---|---|
| jap_02 | 70% (16/23, this laptop) | 78% by content (18/23), but **written in Chinese** (運転資格証要随時携帯, 確保検査并及時修復異常) |
| jap_01 | 67% (6/9) | 33% (3/9), and adds the wrong quiz answer as a step: アウトリガーをコンクリート蓋に直接設置する |
| jap_03 | 79% (27/34) | not scored (63 near-verbatim steps), the change was already rejected |

With less Japanese text per call the model switched to Chinese, and without the whole quiz in one chunk it lost
which answer was correct.

### Change 3b — Japanese steps: keep 24-segment chunks, only replace the "2 to 8 steps" hint (A3) — REJECTED

The hint was replaced with "a section that is a list of rules gives one step per rule".

| Video | Before | After |
|---|---|---|
| jap_02 | 70% (16/23) | **written in Chinese again** (運転資格証要時刻携帯, 確実実施検査，発現異常要修理) |
| jap_01 | 67% (6/9) | 56% (5/9) |

The wording change alone pushes the model into Chinese. **Lesson:** the Japanese prompt is fragile, and small
rewordings flip the language. The changes that worked (6, 7) leave the prompt alone and add text taken from the
transcript.

### Change 4 — a safety prompt asking for hazard warnings and their causes (A5) — REJECTED

| Video | Tools | Safety | A5 before → after |
|---|---|---|---|
| jap_01 | 6/7 → 5/7 | 3/6 → 3/6 | 69% → 62% |
| jap_02 | 9/10 → 9/10 | 0/6 → 2/6 | 56% → 69% |
| jap_03 | 8/12 → 9/12 | 3/8 → 3/8 | 55% → 60% |

A small gain alone (+2 safety points out of 20), but the whole answer changes, so the tools list changed too
(jap_01 lost レバー and ボタン, jap_03 lost フォークリフト), and the jap_02 safety list grew to 18 items, mostly the
rules repeated. Combined with change 6 it scored lower than change 6 alone (Japanese A5 total 217 against 225).

### Change 6 — add the transcript's hazard warnings to the safety list (A5) — KEPT

`extract_tools_safety.add_hazard_warnings`, Japanese. Sentences with a hazard or consequence word (恐れ, 危険, 災害,
転倒, 破損, 感電, 割れ, 崩れ, 潜り込, 取り消し, 当たる, 働かない, …) are added from the transcript, with the segment
before when it runs on into them. They are quotes, so nothing is invented. A warning the two speech recognisers
disagree on is marked 要確認. Statistics (死亡災害は約32%) and points already in the list are skipped.

| Video | Safety before → after | A5 before → after | Added |
|---|---|---|---|
| jap_01 | 3/6 → 4/6 | 69% → 77% | バランスが崩れる (tyres on the ground), 潜り込んでしまう, 割れてしまった |
| jap_02 | 0/6 → 5/6 | 56% → 88% | 6 warnings, incl. 警告を無視すると災害が発生する恐れ, 免許取り消しになる場合 |
| jap_03 | 3/8 → 4/8 | 55% → 60% | 前に行きますとマ(ス)トが当たります |

**A5 average: 66% → 72%** (target 70%). Not counted: jap_02 このように直接地盤に接すると検討する恐れ — the hazard
word itself is a speech error (転倒する恐れ), so the point is not carried. The added quotes keep speech errors
(プレーン for クレーン, マウスド for マスト); the reviewer corrects them like any other text.
Measured by applying the step to the current (committed) model lists; the full pipeline run is in the final check.

### Change 7 — add the transcript's instruction sentences that no step covers (A3) — KEPT

`step_split.add_missed_instructions`, Japanese. A transcript sentence that ends as a clear instruction or rule
(〜ください, 〜しましょう, 〜禁止, 〜いけません, 〜必要があります, 〜お願いしたい) and that no step's wording covers is added
as a step, word for word. Nothing is invented. Added steps go through the same 要確認 marking by time.

| Run | jap_02 before | jap_02 after | Added |
|---|---|---|---|
| Committed steps (old laptop) | 74% (17/23) | **87% (20/23)** | 敷鉄板で補強, 共吊りは禁止, 斜め吊り・横引きは禁止 (+ その点を心がけて…, not a reference step) |
| Today's run (this laptop) | 70% (16/23) | **87% (20/23)** | 見える位置で合図, 合図を復唱, 共釣りは禁止, 吊り荷走行は禁止 (+ その点を心がけて…) |

jap_01: nothing added (its narration has no sentence ending like this), 67% stays. jap_03: adds
ここではチルトレバーは絶対使わないでください, the rule the current step contradicts (チルトレバーで下ろします). That
rule is reference step 13. It is still not counted as found, because the wrong step stays beside it, so 79% stays.

**A3 average: 67% → 69%** (target 80%), on the old laptop's files.

**Checked on a video not used for tuning (jap_04, disc grinder; no reference SOP, so no score).** The word lists of
changes 6 and 7 were chosen while looking at jap_01–03, so both were run on jap_04's saved outputs:
- Change 7 found two real rules the model had dropped: 軍手をしてはいけません, and checking that the wheel's rated speed
  and size match the machine. It also added 5 useless steps: 4 that only point elsewhere (ご覧の点を守ってください) and
  1 already inside a longer step. Both faults are fixed: jap_04 now gets only the two real rules. On jap_01–03 the
  only difference is that その点を心がけて… is no longer added; the scores do not change.
- Change 6 added one point, the inspection of the wheel for cracks (ひび、割れ). True, but it is a check, not a hazard
  warning, and it repeats a step. Left as it is.

### Change 5 — English: in a process video, each process stage is a step (A3) — KEPT

eng_05 is a factory documentary in the passive voice ("the bottles are labelled"). The English prompt kept only
actions a worker is told to do, so most process stages were dropped. A rule in the chunk prompt and the clean-up
prompt now keeps each stage of a process the narrator describes.

| eng_05 | Before | After |
|---|---|---|
| First run (random settings) | 57% (13/23) | 83% (19/23) |
| Fixed settings (change 9), final code | not run | **87% (20/23)**, order still 100% |

Found now and not before: dilute the syrup, add sweetener, label, inspect bottles, warm to room temperature, seal
the cans, pack the cans. Still missing: water from the wells and syrup by forklift (first 40 s), final inspection.
The first run alone did not prove the gain, because English runs were random then. The fixed-settings run confirms it.

### Change 8 — English: each action the presenter shows in the first person is a step (A3) — REJECTED

eng_01 and eng_03 are demonstrations ("I like to use a clamp", "I found the blood vessel"). A rule in the chunk prompt
asked for each action the presenter shows, written as an instruction. The first single runs looked good (eng_01 1 → 2
of 4, eng_03 12 → 15 of 19), but those runs were random. With fixed settings (table under change 10) it finds fewer
steps than the same code without it. It is not in the code.
A first version used eng_01's own sentences as examples. That run is not counted: it tests the prompt on its own examples.

### Change 9 — English: fixed settings (A3) — KEPT

English step_split ran with no fixed seed and the model's default (high) temperature, so every run came out different
and earlier English numbers were single random runs. English now uses the settings Japanese always had: seed 7,
temperature 0.1, context 8192. All five videos were run again (table under change 10). With change 5 it scores 80 of
93 steps, against 66 of 93 before Task 5. The effect of the settings alone was not measured apart from change 5.

### Change 10 — English: a clean-up pass that lists what to remove instead of rewriting the list (A3) — REJECTED

The rule for choosing was fixed before the results were in: the highest average A3 over the five English videos wins,
and if two are within one step, the one with fewer lines wins.

Steps found / lines in the list (fixed settings, before change 13):

| Version | eng_01 (4) | eng_02 (30) | eng_03 (19) | eng_04 (17) | eng_05 (23) | Found | Average |
|---|---|---|---|---|---|---|---|
| Before Task 5 (one random run each) | 1 | 24 | 12 | 16 | 13 | 66 | 64% |
| **Change 9 only (chosen)** | 2 / 2 | 27 / 72 | 15 / 38 | 16 / 43 | 20 / 39 | **80** | **80%** |
| Changes 9 + 10 | 2 / 2 | 26 / 56 | 15 / 50 | 15 / 52 | 21 / 38 | 79 | 79% |
| Changes 9 + 8 | 2 / 2 | 23 / 56 | 14 / 29 | 13 / 51 | 21 / 44 | 73 | 74% |
| Changes 9 + 8 + 10 | 3 / 3 | 20 / 36 | 15 / 44 | 14 / 48 | at most 21* | at most 73 | at most 79% |

\* Not run: change 8's draft for eng_05 already misses 2 of the 23 steps before any clean-up, so this version could not win.

Change 10 removed real steps on eng_02 ("Increase stitch length…", "Continue sewing the rest of your seam").
All lists were scored in one pass against the reference. The scores have not been checked by a reviewer yet.

### Change 11 — Japanese steps: use the list of known speech errors (A3, A15) — KEPT

The tools stage already corrected known errors from `reference/Japanese/asr_corrections.txt` (ジャッキレース → ジャッキベース,
タフ化防止装置 → 過負荷防止装置). The steps now get the same corrections, and each one is logged. A step with English letters
the speech does not have (高ness for 高さ) is marked 要確認.
**Limit:** the list was built from jap_01–03. It fixes those errors in new videos too, but new errors need new entries,
so on a new video more mistakes will be left than these numbers suggest.

### Change 12 — keep a safety point the model tagged "記載なし" (A5) — KEPT

The model sometimes added "- 記載なし" (none stated) to a real safety point, and the whole point was deleted without a
log line. Only the tag is cut now. jap_03 gets back 2 points, including チルトレバーは絶対使わないでください.
jap_01 and jap_02 are unchanged.

Also fixed: a step the presenter warns against ("Use your drill battery as a hammer") is marked [UNCLEAR]. No false
marks on the other English videos.

### Change 13 — English: drop a step that its neighbour already says (editing time) — KEPT

A step goes only if a step at most 2 places and 12 seconds away does the same action and contains all its words
("Turn fabric" beside "Turn the fabric and continue sewing the other side"). No model call.

| | eng_01 | eng_02 | eng_03 | eng_04 | eng_05 |
|---|---|---|---|---|---|
| Lines before → after | 2 → 2 | 72 → 63 | 38 → 36 | 43 → 37 | 39 → 38 |

No reference step is lost on any video.

## Final result (27 December 2026, full pipeline on this laptop)

| Video | A3 before | A3 now | A4 now | A5 before | A5 now |
|---|---|---|---|---|---|
| eng_01 | 25% (1/4) | 50% (2/4) | 100% | 100% | 100% (2/2) |
| eng_02 | 80% (24/30) | 90% (27/30) | 89% | 81% | 81% (13/16) |
| eng_03 | 63% (12/19) | 79% (15/19) | 87% | 44% | 44% (7/16) |
| eng_04 | 94% (16/17) | 94% (16/17) | 100% | 50% | 50% (9/18) |
| eng_05 | 57% (13/23) | 87% (20/23) | 100% | 74% | 74% (14/19) |
| jap_01 | 67% (6/9) | 56% (5/9) | 100% | 54% | 77% (10/13) |
| jap_02 | 74% (17/23) | 87% (20/23) | 95% | 63% | 88% (14/16) |
| jap_03 | 79% (27/34) | 74% (25/34) | 100% | 40% | 55% (11/20) |
| **Average** | **67%** | **77%** | **96%** | **63%** | **71%** |

| KPI | Target | Before | Now | |
|---|---|---|---|---|
| A3 Steps found | 80% | 67% | **77%** | 3 points short |
| A4 Step order | 90% | 97% | 96% | met |
| A5 Tools and safety | 70% | 63% | **71%** | met |
| A15 要確認 marks | 70% | 55% | **89%** (16/18) | met |

**How to read these numbers**
- English averages 80%, Japanese 72%.
- jap_01 and jap_03 went down although no Japanese prompt changed. The "before" files were made on the old laptop. The
  same model and seed give slightly different text on this one. With the old laptop's files plus change 7, A3 would be
  79%, but 77% is what the code produces here.
- The new Japanese step lists carry fewer mistakes, so the A15 total fell from 22 to 18. The new steps were judged a
  little more strictly than the first time (駐車スケース now counts as a mistake), so 64% and 89% are not an exact
  comparison. 25 of 66 steps are marked, and 11 marks point at no mistake.
- The changes were chosen on these same eight videos, so a new video can score lower. Only changes 6 and 7 were also
  tried on another video (jap_04), without a score.
- One safety problem is left: jap_03 says チルトレバーで下ろします right after the rule never to use the tilt lever. Both
  recognisers hear it that way and the caption says リフトレバー. The step is marked 要確認, and a reviewer must fix it.
- Ollama updated itself from 0.40.25 to 0.40.26 on 27 December, before all the fixed-settings runs.
