"""The recordings in sounds/ are computer-made voices reading made-up offers."""
import io
import wave
from pathlib import Path

import pytest

from app import speech
from app.config import settings
from app.extraction import read_claims

SOUNDS = Path(__file__).parent / "sounds"
needs_models = pytest.mark.skipif(not (Path(settings.speech_models) / "hi").exists(), reason="run scripts/get_speech_models.py")


def silence(seconds: float, rate: int = 16_000) -> bytes:
    out = io.BytesIO()
    with wave.open(out, "wb") as sound:
        sound.setnchannels(1)
        sound.setsampwidth(2)
        sound.setframerate(rate)
        sound.writeframes(b"\0\0" * int(rate * seconds))
    return out.getvalue()


@pytest.mark.parametrize("said,written", [
    ("पैंतालीस हजार रुपए", "45,000 रुपए"), ("एक लाख दस हजार", "1,10,000"), ("साढ़े तीन लाख", "3,50,000"), ("डेढ़ लाख", "1,50,000"),
    ("दो सौ पचास", "250"), ("एक नौकरी है", "एक नौकरी है"), ("forty five thousand rupees", "45,000 rupees"),
    ("two lakh fifty thousand", "2,50,000"), ("one job", "One job"), ("nine eight seven six five four three two one zero", "9876543210")])
def test_spoken_numbers_become_digits(said, written):
    assert speech.tidy(said) == written


def test_hindi_number_words_are_in_order():
    assert len(speech._HINDI) == len(set(speech._HINDI)) == 100
    assert [speech._HINDI.index(w) for w in ("दस", "बीस", "तीस", "चालीस", "पचास", "साठ", "सत्तर", "अस्सी", "नब्बे")] == list(range(10, 100, 10))


@needs_models
def test_a_spoken_hindi_offer_is_understood(client):
    reply = client.post("/api/speech", files={"file": ("v.wav", (SOUNDS / "hindi.wav").read_bytes())}, data={"lang": "hi"})
    claims = read_claims(reply.json()["text"])
    assert (claims.country, claims.visa, claims.fee_total, claims.payment) == ("Thailand", "tourist", 60000, ["cash"])


@needs_models
def test_a_spoken_english_offer_is_understood(client):
    reply = client.post("/api/speech", files={"file": ("v.wav", (SOUNDS / "english.wav").read_bytes())}, data={"lang": "en"})
    claims = read_claims(reply.json()["text"])
    assert (claims.country, claims.visa, claims.fee_total) == ("United Arab Emirates", "work", 25000)


@needs_models
def test_silence_says_so(client):
    reply = client.post("/api/speech", files={"file": ("v.wav", silence(2))}, data={"lang": "hi"})
    assert (reply.status_code, reply.json()["detail"]) == (422, "no_speech")


@pytest.mark.parametrize("data,code", [(b"not a sound", "bad_recording"), (silence(1, 8000), "bad_recording"), (silence(121), "too_long")],
                         ids=["not-sound", "wrong-rate", "too-long"])  # the default id would hold the whole recording
def test_bad_recordings_are_refused(client, data, code):
    reply = client.post("/api/speech", files={"file": ("v.wav", data)}, data={"lang": "en"})
    assert (reply.status_code, reply.json()["detail"]) == (422, code)


def test_missing_models_are_explained(client, tmp_path):
    speech._model.cache_clear()
    object.__setattr__(settings, "speech_models", (before := settings.speech_models) and str(tmp_path))
    try:
        reply = client.post("/api/speech", files={"file": ("v.wav", silence(1))}, data={"lang": "hi"})
        assert (reply.status_code, reply.json()["detail"]) == (503, "voice_not_set_up")
    finally:
        object.__setattr__(settings, "speech_models", before)
        speech._model.cache_clear()
