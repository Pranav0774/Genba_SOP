import re
import unicodedata

from rapidfuzz.distance import Levenshtein

PUNCTUATION = re.compile(r"[\s、。，．,.!！?？「」『』（）()\[\]【】・…‥:：;；\"'“”‘’〜~]")
TRANSCRIPT_STAMP = re.compile(r"\[\d+(?:\.\d+)?s\s*->\s*\d+(?:\.\d+)?s\]")
GROUND_TRUTH_STAMP = re.compile(r"\[\d{1,2}:\d{2}(?::\d{2})?(?:\s*[–\-~]\s*\d{1,2}:\d{2}(?::\d{2})?)?\]")


def normalize(text):
    return PUNCTUATION.sub("", unicodedata.normalize("NFKC", text).lower())


def clean_file_text(text):
    text = re.sub(r"^(TIMESTAMPED|Source:|TRANSCRIPT\s*$).*$", "", text, flags=re.MULTILINE)
    text = re.sub(r"Speaker \d+ \(\d{2}:\d{2}\)", "", text)
    text = TRANSCRIPT_STAMP.sub("", text)
    text = GROUND_TRUTH_STAMP.sub("", text)
    return text


def char_errors(reference, hypothesis):
    ref, hyp = normalize(reference), normalize(hypothesis)
    counts = {"replace": 0, "delete": 0, "insert": 0}
    for op in Levenshtein.editops(ref, hyp):
        counts[op.tag] += 1
    return counts["replace"], counts["delete"], counts["insert"]


def cer(reference, hypothesis):
    s, d, i = char_errors(reference, hypothesis)
    return (s + d + i) / max(len(normalize(reference)), 1)


def disagreement(a, b):
    a, b = normalize(a), normalize(b)
    return Levenshtein.distance(a, b) / max(len(a), len(b), 1)
