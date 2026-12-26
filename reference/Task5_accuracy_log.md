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
