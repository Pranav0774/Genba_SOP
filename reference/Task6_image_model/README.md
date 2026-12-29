# Task 6: why the image model (qwen2.5vl) is not in the app

**Decision (27 December 2026): not used.** qwen2.5vl:7b reads captions very well, but it needs about 87 seconds a photo
on this laptop. When it lists tools it names some that are not there. A reviewer already sees the same photos, with
their captions, in the app and in the Word file.

Tested on this laptop: CPU only (i7-1255U, 16 GB RAM), Ollama 0.40.26, on the step photos of five of the test videos.

## Pass rules, written before the results

| Use | Passes when |
|---|---|
| Read the on-screen captions in the step photos (Japanese) | at least 90% of the captions are right (punctuation ignored) and at most 1 photo without a caption gets a made-up one |
| Name tools seen in the step photos (eng_03, eng_04) | it finds at least half of the tools the transcript missed, with at most 1 wrong tool per video |

Time decides where a passing use goes. Up to 10 seconds a photo: part of the normal run. Up to 60 seconds: a button the
reviewer can press. Slower: not in the app.

## Results

| Use | Found | Wrong | Time | Result |
|---|---|---|---|---|
| Captions, one photo at a time | **16 of 16** right | 4 of 6 photos with no caption got a sign instead (the school name on the forklift, the crane's AML switch) | 87 s a photo, 49 min for jap_03 | fails: signs, and too slow |
| Captions, four photos in one image | 16 of the first 24 right (jap_03) | captions given to the wrong photo, letters dropped (リフレーバー) | 24 s a photo | fails |
| The same with a number above each photo | stopped after 8 photos: the same captions went to the wrong photos | | 26 s a photo | fails |
| Tools in eng_03, four photos in one image | 3 of 6 missing tools: saw, wood glue, pencil | hammer (5 of 9 groups), power sander, screwdriver, vise | 14 min | fails: wrong tools |
| Tools in eng_04, four photos in one image | 4 of 6: saw, clamps, wood glue, tape measure | hammer (5 of 10 groups), screwdriver, nails, power sander, toolbox | 16 min | fails: wrong tools |

- **Time does not depend on the photo size.** Every image costs about 1,100 tokens, so smaller photos are not faster.
- **Keeping only tools named in at least two groups** was tried after seeing eng_03. It leaves 1 wrong tool there, but
  3 on eng_04 (hammer, screwdriver, nails), so it does not pass either.
- In three of the 19 tool groups the model repeated "power drill" until it was cut off.

## What the captions would have fixed

jap_03 shows captions on screen, and they carry the right words for about 6 of its 14 mistakes. The important one is
step 13: the step says チルトレバーで下ろします, the caption says **リフトレバーで降ろします**. The model read it correctly.
A reviewer sees the same caption in the photo beside that step, so the gain is small for 49 minutes of waiting.
jap_01 has captions on 2 of its 11 step photos, eng_03 on none and eng_04 on 2 of 37. The other videos were not checked.

## Choosing photos with the model

`generate_sop_docx.py` also has an older mode that picks photos from the model's descriptions (`MATCHING = "content"`).
It is off. It would describe 58 photos for jap_03, about 84 minutes at 87 seconds each. Its saved descriptions also
have errors: a jack base on soil in jap_01 is described as a mole. Its choices were not scored in this test. The app
picks a frame by time and sharpness with no model, in about a minute for jap_03.

## When to look again

- **On a computer with an NVIDIA GPU.** Speed is the only thing against reading captions, apart from the signs. Not
  measured here.
- **Tool names** need a model that does not invent tools, or a reviewer who confirms each one. eng_03 and eng_04 have the
  lowest tools and safety scores (44% and 50%) because the presenter uses tools without naming them. Until then the
  reviewer should add the tools seen in the photos.

The setup does not need `qwen2.5vl:7b` (6 GB).

## Files

- `caption_truth.json`, `tools_truth.json`: the right answers, written from the photos before the model ran,
  not yet checked by a reviewer. The ladder in eng_03 was missed there and was not counted as wrong.
- `captions_one_photo.json`, `captions_four_photos.txt`, `captions_four_photos_numbered.txt`, `tools_eng_03.json`,
  `tools_eng_04.json`: the model's answers.
- `run_one_photo.py`, `run_four_photos.py`: the test scripts.
