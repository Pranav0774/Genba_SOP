# Task 3: real timings

## 1. Upload to Word file

Measured on 29 December 2026 with `eng_04.mp4` (9.9 minutes, 1.2 GB, English), added as a new video. The run used the same
functions as the app's upload, stage and build buttons, one after the other with no waiting between them.

| Stage | Time |
|---|---|
| Upload (save the file) | 1 s |
| Speech to text (faster-whisper small) | 2 min 47 s |
| Split into steps (qwen2.5:7b-instruct) | 15 min 48 s |
| Tools and safety | 1 min 40 s |
| Pick a photo for each step | 1 min 11 s |
| Build the Word file | 7 s |
| **Total** | **21 min 45 s** |

Target: 60 minutes or less on a laptop CPU. **Met.** The total includes about 10 seconds to read the video from the disk.
The Word file has 40 steps, each with one photo.

Splitting into steps takes 73% of the time. Its length depends on how much is said in the video, not only on its length.

**Machine:** Lenovo 82RK, Intel Core i7-1255U (10 cores, 12 threads), 16 GB RAM, no NVIDIA GPU (everything runs on the
CPU), SSD, Windows 11 Home. On the charger, Balanced power plan. Chrome, Spotify and Dropbox were open when it started.
Ollama 0.40.26, faster-whisper 1.2.1.

**Limits:** one video, one run. Japanese videos use the larger large-v3 speech model, so they will take longer; that
has not been timed.

## 2. Edit time for one SOP (estimate)

**Estimate: about 33 minutes, somewhere between 23 and 52. This is not a measured time.** Target: 30 minutes or less, so
the target is **not shown to be met**. In November the developer's own reviews of eng_02, eng_06 and jap_01 took under 10
minutes each. To measure it, a person has to correct one SOP in the review app while it is timed.

How the estimate was made: the whole `eng_04` SOP from the run above was corrected (`eng_04_before_edit.docx` ->
`eng_04_after_edit.docx`), every change was counted, and the time a person needs for each kind of change was assumed.

| Work | Amount | Low | Middle | High | Assumed (low / middle / high) |
|---|---|---|---|---|---|
| Watch the video while checking | 9.9 min | 8.1 | 10.0 | 15.0 | advert skipped / played once / with rewinding |
| Type new wording | 1,457 characters | 5.8 | 7.3 | 11.7 | 50 / 40 / 25 words a minute |
| Decide on and open each changed line | 28 | 2.3 | 4.7 | 7.0 | 5 / 10 / 15 s each |
| Untick lines that are not steps | 18 | 0.9 | 1.5 | 2.4 | 3 / 5 / 8 s each |
| Change the tools and safety lists | 19 lines | 1.0 | 1.6 | 3.2 | 3 / 5 / 10 s each |
| Check the photo of each step | 22 | 1.1 | 1.8 | 2.9 | 3 / 5 / 8 s each |
| Find a better photo | 10 | 2.5 | 4.2 | 6.7 | 15 / 25 / 40 s each |
| Read once more and build | 1 | 1.0 | 2.0 | 3.0 | |
| **Total (minutes)** | | **22.7** | **33.1** | **51.9** | |

What the edit changed: 40 lines became 22 steps. 18 were unticked (introduction, battery advert, repeats, closing tips), 20
were reworded and 2 kept as they were; 4 start times and 10 photos were changed; 9 wrong tools were removed and 3 added;
5 safety points were typed in, because the app found none. The reference SOP had been seen before editing.

**Problem found in the app, now fixed:** a step added in the Steps table came out as the last step of the Word file. The
app now puts the steps in order of their start time. In this edit, made before the fix, the missing steps were typed over
unwanted lines in the right place instead.

## 3. Found during the run: a new transcript gives a different step list

The saved `eng_04` transcript was made in September. Today the same audio (identical file) and the same model gave a
transcript with about 53 of 1,434 words different, probably because the speech software's version has changed since then
(not confirmed). The step list made from it is different too:

| | Saved transcript (Task 5 score) | New transcript (this run) |
|---|---|---|
| A3 steps found | 94% (16 of 17) | 76% (13 of 17) |
| A5 tools and safety found | 50% (9 of 18) | 67% (12 of 18) |

The new transcript is as accurate as the saved one (word error rate 8.42% against 8.35%), so the difference comes from the
step splitting, which reacts to small changes in wording.

Steps no longer found: measurements and cut list, cutting all parts at the start, the screws at each leg joint. (Gluing
the joints was missing in both.) Scored in one pass, not yet checked by a reviewer.

The Task 5 scores were all measured from the saved transcripts, so a new upload of the same video can score higher or
lower than the report says.

## Files

- `eng_04_before_edit.docx`, `eng_04_after_edit.docx`: the Word file before and after the edit
- `task3_10min_timing.json`, `time_run.py`: the measured times and the script that measured them
- `edit_counts.json`: the counted changes
- `new_transcript_run/`: transcript, steps and tools list of this run
