"""Matching modes and mappings into decoded source characters."""
from array import array
from collections import deque
from difflib import SequenceMatcher
import unicodedata

import regex

MODES = ("exact", "normalized", "flexible", "fuzzy", "regex")
REGEX_TIMEOUT = 0.15
MAX_QUERY = 256
_ARABIC = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي", "ـ": ""})
_GRAPHEMES = regex.compile(r"\X")
_WORDS = regex.compile(r"\w+")


def _mapped(text, mode, cancelled=lambda: False):
    result = []
    starts = array("I")
    ends = array("I")
    fold_marks = mode in ("flexible", "fuzzy")
    for number, cluster in enumerate(_GRAPHEMES.finditer(text)):
        if number % 4096 == 0 and cancelled():
            break
        segment = unicodedata.normalize("NFKD", cluster[0]).casefold()
        if fold_marks:
            segment = "".join(c for c in segment if not unicodedata.category(c).startswith("M")).translate(_ARABIC)
        for char in segment:
            if char.isspace():
                if not result:
                    continue
                if result[-1] == " ":
                    ends[-1] = cluster.end()
                    continue
                char = " "
            result.append(char)
            starts.append(cluster.start())
            ends.append(cluster.end())
    if result and result[-1] == " ":
        result.pop()
        starts.pop()
        ends.pop()
    return "".join(result), starts, ends


def normalize(text, mode):
    if mode in ("exact", "regex"):
        return text, list(range(len(text)))
    value, starts, _ = _mapped(text, mode)
    return value, list(starts)


def prepare(query, mode, threshold):
    if mode not in MODES:
        raise ValueError("Invalid search mode")
    if not query.strip() or len(query) > MAX_QUERY:
        raise ValueError("Enter a searchable phrase of 1–256 characters")
    if not .70 <= threshold <= 1:
        raise ValueError("Threshold must be between .70 and 1")
    if mode == "regex":
        repeats = regex.findall(r"\{(\d+)(?:,(\d*))?\}", query)
        if any(int(value) > 10_000 for limits in repeats for value in limits if value):
            raise ValueError("Regular expression repetitions are limited to 10,000")
        try:
            return regex.compile(query, regex.VERSION1)
        except (regex.error, OverflowError, RecursionError) as exc:
            raise ValueError(f"Invalid regular expression: {exc}") from exc
    if mode == "exact":
        return query
    target, _, _ = _mapped(query, mode)
    if not target:
        raise ValueError("Enter a searchable phrase of 1–256 characters")
    if mode == "fuzzy":
        target = _WORDS.findall(target)
        if not target:
            raise ValueError("Approximate mode requires words")
    return target


def _literal(text, target):
    cursor = 0
    while (index := text.find(target, cursor)) != -1:
        cursor = index + len(target)
        yield index, cursor, 1.0


def _fuzzy(text, target, threshold, cancelled):
    wanted = " ".join(target)
    window = deque(maxlen=len(target))
    for number, word in enumerate(_WORDS.finditer(text)):
        if number % 256 == 0 and cancelled():
            return
        window.append(word)
        if len(window) < len(target):
            continue
        length = len(window) - 1 + sum(w.end() - w.start() for w in window)
        if min(length, len(wanted)) * 2 < threshold * (length + len(wanted)):
            continue
        candidate = " ".join(w[0] for w in window)
        score = SequenceMatcher(None, wanted, candidate, autojunk=False).ratio()
        if score >= threshold:
            yield window[0].start(), word.end(), score


def matches(text, target, mode, threshold, cancelled=lambda: False):
    if mode == "exact":
        yield from _literal(text, target)
        return
    if mode == "regex":
        for match in target.finditer(text, timeout=REGEX_TIMEOUT):
            if match.start() < match.end():
                yield match.start(), match.end(), 1.0
        return
    data, starts, ends = _mapped(text, mode, cancelled)
    notes = _fuzzy(data, target, threshold, cancelled) if mode == "fuzzy" else _literal(data, target)
    previous = None
    for start, end, score in notes:
        span = starts[start], ends[end - 1]
        if span != previous:
            yield span[0], span[1], score
            previous = span


def spans(text, query, mode, threshold):
    yield from matches(text, prepare(query, mode, threshold), mode, threshold)
