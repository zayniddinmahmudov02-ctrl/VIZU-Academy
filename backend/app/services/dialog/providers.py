"""Provider adapters of VIZU Dialog: Text-to-Speech, Speech-to-Text and pronunciation assessment behind small, switchable interfaces.

    TTS  : gemini | openai | google (Cloud Text-to-Speech) | piper (offline voice inside this backend, local_tts.py) | browser (no server audio)      -> synthesize(text, voice, slow) -> (bytes, mime)
    STT  : gemini | openai | groq (the existing services/speech service, with its Groq fallback) -> transcribe(data, mime) -> TranscriptionResult
           vosk (offline German model inside this backend, vosk_stt.py: no key, no network, no cloud fallback)
    PRON : none | azure (Azure Pronunciation Assessment: accuracy / fluency / completeness / prosody / phonemes)

Capabilities differ and are never pretended: only Azure returns pronunciation scores and phonemes; Gemini STT returns qualitative observations; Whisper only text + a
log-probability confidence. API keys are read from `settings` here and never leave the server. Every network call goes through `http_post` (one place to mock in tests - no test
makes a real paid call). Failures raise ProviderError; the engine decides about fallbacks."""

import base64
import json
import logging
import os
import tempfile
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path

from app.core.config import settings
from app.services.dialog import audio, config, local_tts
from app.services.dialog.pronunciation import ProviderPron

log = logging.getLogger("vizu.dialog")
TTS_ORDER = ("gemini", "openai", "google", "piper")


class ProviderError(Exception):
    """A provider failed (network, quota, bad answer). The message never contains a key."""


def http_post(url: str, body: bytes, headers: dict, timeout: float = 30.0) -> bytes:
    request = urllib.request.Request(url, data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.read()
    except urllib.error.HTTPError as exc:
        raise ProviderError(f"HTTP {exc.code}") from None
    except Exception as exc:  # noqa: BLE001 - network, timeout, TLS
        raise ProviderError(type(exc).__name__) from None


# ---------------------------------------------------------------- TTS ----


def tts_configured() -> dict[str, bool]:
    return {"gemini": bool(settings.GEMINI_API_KEY), "openai": bool(settings.OPENAI_API_KEY), "google": bool(settings.GOOGLE_TTS_API_KEY), "piper": local_tts.available()}


def tts_chain(chosen: str = "") -> list[str]:
    """The providers to try, best first: the chosen one (admin setting, then DIALOG_TTS_PROVIDER) when its key is set, then the other configured ones. 'browser' = none."""
    name = (chosen or settings.DIALOG_TTS_PROVIDER or "gemini").strip().lower()
    if name == "browser":
        return []
    ready = tts_configured()
    return [p for p in dict.fromkeys([name, *TTS_ORDER]) if ready.get(p)]


GEMINI_VOICES = ("Kore", "Puck", "Charon", "Aoede", "Zephyr")
OPENAI_VOICES = ("nova", "alloy", "shimmer", "echo", "fable", "onyx")
GOOGLE_VOICES = ("de-DE-Neural2-G", "de-DE-Neural2-H")


def _gemini_tts(text: str, voice: str, slow: bool) -> tuple[bytes, str]:
    """generateContent of the 2.5 TTS models (documented request/response). Auth via the x-goog-api-key header (a key in the URL ends up in proxy / access logs).
    The Gemini 3.x TTS models use a different (Interactions) API that is NOT implemented: with such a model the call fails with a ProviderError and the chain moves on."""
    model = settings.DIALOG_GEMINI_TTS_MODEL
    if not model.startswith("gemini-2.5"):
        raise ProviderError("gemini TTS model not supported by this adapter")
    style = "Sprich langsam, klar und freundlich wie eine Sprachlehrerin" if slow else "Sprich klar und freundlich"
    payload = {
        "contents": [{"parts": [{"text": f"{style}: {text}"}]}],
        "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice if voice in GEMINI_VOICES else "Kore"}}}},
    }
    raw = http_post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent", json.dumps(payload).encode(), {"Content-Type": "application/json", "x-goog-api-key": settings.GEMINI_API_KEY}, 60)
    try:
        part = json.loads(raw)["candidates"][0]["content"]["parts"][0]["inlineData"]
        pcm = base64.b64decode(part["data"])
        rate = 24000
        for piece in str(part.get("mimeType", "")).split(";"):
            if piece.strip().startswith("rate="):
                rate = int(piece.split("=")[1])
    except Exception as exc:  # noqa: BLE001
        raise ProviderError(f"gemini TTS answer unreadable ({type(exc).__name__})") from None
    if len(pcm) < 1000:
        raise ProviderError("gemini TTS returned no audio")
    return audio.pcm_to_wav(pcm, rate), "audio/wav"


def _openai_tts(text: str, voice: str, slow: bool) -> tuple[bytes, str]:
    model = settings.DIALOG_OPENAI_TTS_MODEL
    payload: dict = {"model": model, "input": text, "voice": voice if voice in OPENAI_VOICES else "nova", "response_format": "mp3"}
    if model.startswith("tts-1"):
        payload["speed"] = 0.85 if slow else 1.0
    else:
        payload["instructions"] = "Speak German clearly and warmly like a patient language teacher" + (", slowly." if slow else ".")
    data = http_post("https://api.openai.com/v1/audio/speech", json.dumps(payload).encode(), {"Authorization": f"Bearer {settings.OPENAI_API_KEY}", "Content-Type": "application/json"}, 60)
    if len(data) < 500:
        raise ProviderError("openai TTS returned no audio")
    return data, "audio/mpeg"


def _google_tts(text: str, voice: str, slow: bool) -> tuple[bytes, str]:
    payload = {
        "input": {"text": text},
        "voice": {"languageCode": "de-DE", "name": voice if voice in GOOGLE_VOICES else "de-DE-Neural2-G"},
        "audioConfig": {"audioEncoding": "MP3", "speakingRate": 0.85 if slow else 1.0},
    }
    raw = http_post("https://texttospeech.googleapis.com/v1/text:synthesize", json.dumps(payload).encode(), {"Content-Type": "application/json", "X-Goog-Api-Key": settings.GOOGLE_TTS_API_KEY}, 30)
    try:
        data = base64.b64decode(json.loads(raw)["audioContent"])
    except Exception as exc:  # noqa: BLE001
        raise ProviderError(f"google TTS answer unreadable ({type(exc).__name__})") from None
    return data, "audio/mpeg"


def _piper_tts(text: str, voice: str, slow: bool) -> tuple[bytes, str]:
    try:
        return local_tts.synthesize(text, slow), "audio/wav"
    except local_tts.LocalTtsError as exc:
        raise ProviderError(str(exc)[:200]) from None


_TTS = {"gemini": _gemini_tts, "openai": _openai_tts, "google": _google_tts, "piper": _piper_tts}


def synthesize(text: str, chain: list[str], voice: str = "", slow: bool = True) -> tuple[bytes, str, str]:
    """(audio bytes, mime, provider used). Tries the chain in order; ProviderError when every provider failed or none is configured."""
    last = "no TTS provider is configured"
    for name in chain:
        try:
            data, mime = _TTS[name](text, voice, slow)
            return data, mime, name
        except ProviderError as exc:
            last = f"{name}: {exc}"
            log.warning("dialog tts provider failed provider=%s reason=%s", name, exc)
    raise ProviderError(last)


# ---------------------------------------------------------------- STT ----


@dataclass
class Heard:
    text: str
    confidence: float | None
    provider: str
    observations: dict | None


def stt_provider_name(chosen: str = "") -> str:
    return (chosen or settings.DIALOG_STT_PROVIDER or settings.SPEECH_TO_TEXT_PROVIDER or "gemini").strip().lower()


def transcribe(data: bytes, mime: str, chosen: str = "") -> Heard:
    if stt_provider_name(chosen) == "vosk":  # offline model on this server: nothing is sent anywhere, and there is no fallback to a cloud provider
        from app.services.dialog import vosk_stt

        try:
            heard = vosk_stt.transcribe(data, mime)
        except vosk_stt.VoskError as exc:
            raise ProviderError(str(exc)[:200]) from None
        return Heard(heard.text, heard.confidence, "vosk", None)
    from app.services.speech.speech_to_text_service import SpeechToTextError, SpeechToTextService

    suffix = {"audio/wav": ".wav", "audio/ogg": ".ogg", "audio/webm": ".webm", "audio/mpeg": ".mp3", "audio/mp4": ".m4a"}.get(mime, ".bin")
    fd, name = tempfile.mkstemp(prefix="dlg_", suffix=suffix)
    path = Path(name)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
        try:
            result = SpeechToTextService(provider=stt_provider_name(chosen)).transcribe(path, mime, "de")
        except SpeechToTextError as exc:
            raise ProviderError(str(exc)[:200]) from None
        return Heard(result.text, result.confidence, result.provider, result.observations)
    finally:
        path.unlink(missing_ok=True)  # the recording is never kept


# ---------------------------------------------------------- pronunciation ----


def pron_provider_name(chosen: str = "") -> str:
    name = (chosen or settings.DIALOG_PRONUNCIATION_PROVIDER or "none").strip().lower()
    if name == "azure" and not (settings.AZURE_SPEECH_KEY and settings.AZURE_SPEECH_REGION):
        return "none"
    return name if name in ("none", "azure") else "none"


def azure_assess(wav: bytes, reference: str | None) -> ProviderPron:
    """Azure Pronunciation Assessment over REST (needs WAV PCM 16 kHz mono). Only scripted assessment (`reference` = the target sentence) is used: the REST short-audio
    API requires ReferenceText, so a free answer (no reference) is not assessed here (assess_pronunciation returns None and the engine uses the STT-based judgement).
    Word / phoneme scores are read from the nested `PronunciationAssessment` object or, in the flat response variant, from the word itself."""
    if not reference:
        raise ProviderError("azure pronunciation needs a reference text")
    config_json = {"GradingSystem": "HundredMark", "Granularity": "Phoneme", "Dimension": "Comprehensive", "EnableMiscue": True, "ReferenceText": reference}
    headers = {
        "Ocp-Apim-Subscription-Key": settings.AZURE_SPEECH_KEY,
        "Content-Type": "audio/wav; codecs=audio/pcm; samplerate=16000",
        "Accept": "application/json",
        "Pronunciation-Assessment": base64.b64encode(json.dumps(config_json).encode()).decode(),
    }
    url = f"https://{settings.AZURE_SPEECH_REGION}.stt.speech.microsoft.com/speech/recognition/conversation/cognitiveservices/v1?language=de-DE&format=detailed"
    raw = http_post(url, wav, headers, 30)
    try:
        body = json.loads(raw)
        best = body["NBest"][0]
        pa = best.get("PronunciationAssessment") or best
        words = []
        for w in best.get("Words", []):
            wp = w.get("PronunciationAssessment") or w
            words.append({
                "word": w.get("Word"),
                "accuracy": wp.get("AccuracyScore"),
                "error": wp.get("ErrorType"),
                "phonemes": [{"phoneme": p.get("Phoneme"), "accuracy": (p.get("PronunciationAssessment") or p).get("AccuracyScore")} for p in w.get("Phonemes", [])],
            })
    except Exception as exc:  # noqa: BLE001
        raise ProviderError(f"azure answer unreadable ({type(exc).__name__})") from None

    def score(key: str) -> int | None:
        value = pa.get(key)
        return int(round(value)) if isinstance(value, (int, float)) else None

    return ProviderPron("azure", score("AccuracyScore"), score("FluencyScore"), score("CompletenessScore"), score("ProsodyScore"), any(w["phonemes"] for w in words), words)


def assess_pronunciation(chosen: str, wav: bytes | None, reference: str | None) -> ProviderPron | None:
    """The provider's pronunciation result, or None (no provider / not WAV / provider failed - the engine then falls back to the word comparison)."""
    if pron_provider_name(chosen) != "azure" or wav is None or not reference or audio.sniff(wav) != "wav":
        return None
    try:
        return azure_assess(wav, reference)
    except ProviderError as exc:
        log.warning("dialog pronunciation provider failed provider=azure reason=%s", exc)
        return None
