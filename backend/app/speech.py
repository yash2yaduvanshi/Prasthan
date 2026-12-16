"""Offline speech to text in Hindi and Indian English, with Vosk.

The browser records and sends a plain WAV. Nothing goes to an outside speech service, so it works the
same in every browser, and recordings are dropped as soon as they are read.
"""
from __future__ import annotations

import io
import json
import re
import wave
from functools import lru_cache
from pathlib import Path
from threading import Lock

from .config import settings

RATE = 16_000
MAX_SECONDS = 120
_lock = Lock()  # one recording at a time keeps memory low on a small server


class SpeechError(Exception):
    """`code` tells the web app which message to show."""

    def __init__(self, code: str, status: int = 422):
        self.code, self.status = code, status


@lru_cache(maxsize=2)
def _model(lang: str):
    folder = Path(settings.speech_models) / lang
    if not folder.exists():
        raise SpeechError("voice_not_set_up", 503)
    try:
        from vosk import Model, SetLogLevel
    except (ImportError, OSError):
        raise SpeechError("voice_not_set_up", 503) from None
    SetLogLevel(-1)
    return Model(str(folder))


def transcribe(data: bytes, lang: str) -> str:
    try:
        with wave.open(io.BytesIO(data)) as sound:
            if (sound.getnchannels(), sound.getsampwidth(), sound.getframerate()) != (1, 2, RATE):
                raise SpeechError("bad_recording")
            if sound.getnframes() > RATE * MAX_SECONDS:
                raise SpeechError("too_long")
            samples = sound.readframes(sound.getnframes())
    except (wave.Error, EOFError):
        raise SpeechError("bad_recording") from None
    with _lock:
        model = _model(lang)
        from vosk import KaldiRecognizer
        recogniser = KaldiRecognizer(model, RATE)
        parts = []
        for start in range(0, len(samples), 8000):
            if recogniser.AcceptWaveform(samples[start:start + 8000]):
                parts.append(json.loads(recogniser.Result())["text"])
        parts.append(json.loads(recogniser.FinalResult())["text"])
    stop = "।" if lang == "hi" else "."
    lines = [tidy(p) + stop for p in parts if p.strip()]
    if not lines:
        raise SpeechError("no_speech")
    return "\n".join(lines)


# --- spoken words to the form people write ------------------------------------------------------

_FIXES = [(re.compile(p, re.I), r) for p, r in (
    (r"\b(?:do|due|the) by\b", "Dubai"), (r"एयर पोर्ट", "एयरपोर्ट"), (r"\bair port\b", "airport"),
    (r"\bw\.? ?h\.? ?a\.? ?t\.? ?s\.? ?app\b|\bwhat'?s app\b", "WhatsApp"))]

_HINDI = """शून्य एक दो तीन चार पांच छह सात आठ नौ दस ग्यारह बारह तेरह चौदह पंद्रह सोलह सत्रह अठारह उन्नीस
बीस इक्कीस बाईस तेईस चौबीस पच्चीस छब्बीस सत्ताईस अट्ठाईस उनतीस तीस इकतीस बत्तीस तैंतीस चौंतीस पैंतीस छत्तीस सैंतीस अड़तीस उनतालीस
चालीस इकतालीस बयालीस तैंतालीस चवालीस पैंतालीस छियालीस सैंतालीस अड़तालीस उनचास पचास इक्यावन बावन तिरपन चौवन पचपन छप्पन सत्तावन अट्ठावन उनसठ
साठ इकसठ बासठ तिरसठ चौंसठ पैंसठ छियासठ सड़सठ अड़सठ उनहत्तर सत्तर इकहत्तर बहत्तर तिहत्तर चौहत्तर पचहत्तर छिहत्तर सतहत्तर अठहत्तर उनासी
अस्सी इक्यासी बयासी तिरासी चौरासी पचासी छियासी सत्तासी अट्ठासी नवासी नब्बे इक्यानवे बानवे तिरानवे चौरानवे पचानवे छियानवे सत्तानवे अट्ठानवे निन्यानवे""".split()
_ENGLISH = ("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen "
            "seventeen eighteen nineteen").split()
_UNITS: dict[str, float] = {w: i for i, w in enumerate(_HINDI)} | {w: i for i, w in enumerate(_ENGLISH)}
_UNITS |= {w: (i + 2) * 10 for i, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split())}
_UNITS |= {"पाँच": 5, "छः": 6, "छे": 6, "छ": 6, "पन्द्रह": 15, "अट्ठारह": 18, "उन्तीस": 29, "डेढ़": 1.5, "डेढ": 1.5, "ढाई": 2.5, "oh": 0}
_SCALES = {"सौ": 100, "हजार": 1_000, "हज़ार": 1_000, "लाख": 100_000, "hundred": 100, "thousand": 1_000, "lakh": 100_000, "lakhs": 100_000, "lac": 100_000}
_HALF_MORE = {"साढ़े", "साढे"}


def _grouped(number: int) -> str:
    """Indian commas: 110000 -> 1,10,000."""
    text = str(number)
    return re.sub(r"(?<=\d)(?=(\d\d)+$)", ",", text[:-3]) + "," + text[-3:] if len(text) > 3 else text


def _value(words: list[str]) -> int:
    total = current = extra = 0.0
    for word in words:
        if word in _HALF_MORE:
            extra = 0.5
        elif word in _SCALES:
            scale = _SCALES[word]
            if scale == 100:
                current = (current + extra or 1) * 100
            else:
                total, current = total + (current + extra or 1) * scale, 0
            extra = 0
        else:
            current += _UNITS[word]
    return round(total + current)


def _number(words: list[str]) -> str:
    """A run of number words as digits, or unchanged if it is not clearly a number ("one", "एक")."""
    if any(w in _SCALES for w in words):
        return _grouped(_value(words))
    digits = [_UNITS.get(w, 99) for w in words]
    if len(words) >= 7 and all(d < 10 and d == int(d) for d in digits):  # a phone number read out
        return "".join(str(int(d)) for d in digits)
    return " ".join(words)


def tidy(text: str) -> str:
    for pattern, replacement in _FIXES:
        text = pattern.sub(replacement, text)
    out: list[str] = []
    run: list[str] = []
    for word in [*text.split(), ""]:
        if word.lower() in _UNITS or word.lower() in _SCALES or word in _HALF_MORE:
            run.append(word.lower())
            continue
        if run:
            out.append(_number(run))
            run = []
        if word:
            out.append(word)
    joined = " ".join(out)
    return joined[:1].upper() + joined[1:]
