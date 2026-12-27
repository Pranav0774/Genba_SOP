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
| A3 Steps found | 67% | Same step files as the hand scores in `Final_Scores_A3_A4_A5.md`. No step file has changed since. |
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
ここではチルトレバーは絶対使わないでください, the rule the current step contradicts (チルトレバーで下ろします). Its
reference step was already counted as found, so 79% stays.

**A3 average: 67% → 69%** (target 80%).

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

| Video | Before | After |
|---|---|---|
| eng_05 | 57% (13/23) | **83% (19/23)** — order still 100% |

Newly found: dilute the syrup, add sweetener, label, inspect bottles, warm to room temperature, seal the cans.
Still missing: water from the wells and syrup by forklift (first 40 s), final inspection, washing the cans.
Cost: some near-repeats (two "flush with filtered water", two "heat the film") and one non-instruction
("This process involves …"), so a little more editing. One run only — English runs are not seeded and vary —
but the gain is 6 steps, all of them the process stages the rule is for. Run time: 16 minutes.

**A3 average: 69% → 72%.**

### Change 8 — English: each action the presenter shows in the first person is a step (A3) — checking

eng_01 and eng_03 are demonstrations ("I like to use a clamp", "I add some supplemental pieces", "I found the
blood vessel"). The English prompt kept mostly imperative sentences, so these actions were dropped. A rule in the
chunk prompt now keeps each action or choice the presenter shows, written as an instruction. Its examples are
neutral (a blade, a dial). A first version used eng_01's own sentences as examples; that run (3/4) is not
counted, because it tests the prompt on its own examples.

| Video | Before | After |
|---|---|---|
| eng_01 | 25% (1/4) | **50% (2/4)** in both runs: probe on the arm, find the blood vessel. Still missing: choose the probe, adjust the image (drafted once, removed by the clean-up pass) |
| eng_03 | 63% (12/19) | **79% (15/19)**: gains mark the screw locations, clamp before driving screws, supplemental blocks, casters; loses "place the planer" |

Cost on eng_03: one step taken from the sponsor read ("Charge devices via USB ports") and two weak ones ("Use
screws", "Flatten the lines"). Run time: 23 minutes for eng_03.
