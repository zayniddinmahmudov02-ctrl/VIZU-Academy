"""Offline-only voice pipeline for AI Teacher.

German recognition and synthesis reuse the local Vosk / Piper adapters of services/voice_local. Optional whisper.cpp and eSpeak NG
executables are local-only and explicitly configured. This module has no network provider or cloud fallback.
"""

import logging
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import wave
from collections import deque
from io import BytesIO
from importlib.util import find_spec
from pathlib import Path

from fastapi import HTTPException

from app.core.config import settings
from app.services.ai_teacher import service
from app.services.ai_teacher import voice_knowledge
from app.services.voice_local import audio, local_tts, vosk_stt

log = logging.getLogger("vizu.ai_teacher.voice")
MAX_AUDIO_BYTES = 3_000_000
MAX_AUDIO_SECONDS = 30
MAX_TEXT_CHARS = 1000
MAX_SPEAK_CHARS = 600
MAX_TTS_AUDIO_BYTES = 10 * 1024 * 1024
MAX_WHISPER_MODEL_BYTES = 512 * 1024 * 1024
MAX_UZBEK_MODEL_BYTES = 384 * 1024 * 1024
MAX_LANGUAGE_ID_MODEL_BYTES = 100 * 1024 * 1024
MAX_GAPIRING_MODEL_BYTES = 160 * 1024 * 1024
MAX_INFERENCE_CONCURRENT = 1
MAX_INFERENCE_QUEUE = 9
INFERENCE_WAIT_SECONDS = 45
WHISPER_TIMEOUT_SECONDS = 45
MEMORY_LIMIT_BYTES = 4 * 1024 * 1024 * 1024
MEMORY_ADMISSION_LIMIT_BYTES = 3 * 1024 * 1024 * 1024
LANGUAGE_ID_CONFIDENCE_MIN = 0.8
_inference_condition = threading.Condition()
_inference_active = False
_inference_waiting = 0
_gapiring_lock = threading.Lock()
_gapiring_model = None
_gapiring_model_path: Path | None = None
_language_id_lock = threading.Lock()
_language_id_model = None
_language_id_model_path: Path | None = None
_rate_lock = threading.Lock()
_rate_events: dict[tuple[str, str], deque[float]] = {}
_RATE_LIMITS = {"transcribe": (10, 60), "ask": (20, 60), "speak": (40, 60), "feedback": (20, 60)}


def _error(status: int, code: str) -> HTTPException:
    return HTTPException(status_code=status, detail=code)


def _throttle(user_id, bucket: str) -> None:
    limit, window = _RATE_LIMITS[bucket]
    now = time.monotonic()
    key = (str(user_id), bucket)
    with _rate_lock:
        events = _rate_events.setdefault(key, deque())
        while events and now - events[0] >= window:
            events.popleft()
        if len(events) >= limit:
            raise _error(429, "VOICE_RATE_LIMIT")
        events.append(now)
        if len(_rate_events) > 10_000:
            stale = [item for item, timestamps in _rate_events.items() if not timestamps or now - timestamps[-1] >= window]
            for item in stale:
                _rate_events.pop(item, None)


def _acquire_inference():
    global _inference_active, _inference_waiting
    _ensure_memory_headroom()
    deadline = time.monotonic() + INFERENCE_WAIT_SECONDS
    with _inference_condition:
        if _inference_active:
            if _inference_waiting >= MAX_INFERENCE_QUEUE:
                raise _error(503, "VOICE_BUSY")
            _inference_waiting += 1
            try:
                while _inference_active:
                    remaining = deadline - time.monotonic()
                    if remaining <= 0:
                        raise _error(503, "VOICE_BUSY")
                    _inference_condition.wait(remaining)
            finally:
                _inference_waiting -= 1
        _inference_active = True
    try:
        _ensure_memory_headroom()
    except HTTPException:
        _release_inference()
        raise


def _process_rss_bytes() -> int | None:
    try:
        if os.name == "nt":
            import ctypes
            from ctypes import wintypes

            class ProcessMemoryCounters(ctypes.Structure):
                _fields_ = [
                    ("cb", wintypes.DWORD),
                    ("PageFaultCount", wintypes.DWORD),
                    ("PeakWorkingSetSize", ctypes.c_size_t),
                    ("WorkingSetSize", ctypes.c_size_t),
                    ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                    ("PagefileUsage", ctypes.c_size_t),
                    ("PeakPagefileUsage", ctypes.c_size_t),
                    ("PrivateUsage", ctypes.c_size_t),
                ]

            counters = ProcessMemoryCounters()
            counters.cb = ctypes.sizeof(counters)
            kernel32 = ctypes.windll.kernel32
            psapi = ctypes.windll.psapi
            kernel32.GetCurrentProcess.restype = wintypes.HANDLE
            psapi.GetProcessMemoryInfo.argtypes = [
                wintypes.HANDLE, ctypes.POINTER(ProcessMemoryCounters), wintypes.DWORD
            ]
            psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
            measured = psapi.GetProcessMemoryInfo(
                kernel32.GetCurrentProcess(), ctypes.byref(counters), counters.cb
            )
            if not measured:
                return None
            return int(counters.WorkingSetSize)
        statm = Path("/proc/self/statm")
        if statm.is_file():
            resident_pages = int(statm.read_text(encoding="ascii").split()[1])
            return resident_pages * os.sysconf("SC_PAGE_SIZE")
        return None
    except Exception as exc:
        log.warning("voice RSS monitoring failed (%s)", type(exc).__name__)
        return None


def _ensure_memory_headroom() -> None:
    rss = _process_rss_bytes()
    if rss is None:
        raise _error(503, "VOICE_MEMORY_MONITOR_UNAVAILABLE")
    if rss >= MEMORY_ADMISSION_LIMIT_BYTES:
        raise _error(503, "VOICE_MEMORY_PRESSURE")
    current = _cgroup_memory_value("memory.current")
    if current is not None and current >= MEMORY_ADMISSION_LIMIT_BYTES:
        raise _error(503, "VOICE_MEMORY_PRESSURE")


def _cgroup_memory_value(name: str) -> int | None:
    if os.name == "nt":
        return None
    try:
        cgroup = Path("/proc/self/cgroup").read_text(encoding="ascii")
        relative = next(line.split("::", 1)[1] for line in cgroup.splitlines() if line.startswith("0::"))
        root = Path("/sys/fs/cgroup").resolve()
        target = (root / relative.lstrip("/") / name).resolve()
        if root not in target.parents or not target.is_file():
            return None
        value = target.read_text(encoding="ascii").strip()
        return None if value == "max" else int(value)
    except (OSError, StopIteration, ValueError):
        return None


def _cgroup_memory_limits_enforced() -> bool:
    return (
        settings.AI_TEACHER_VOICE_MEMORY_STRESS_TESTED
        and _cgroup_memory_value("memory.high") == MEMORY_ADMISSION_LIMIT_BYTES
        and _cgroup_memory_value("memory.max") == MEMORY_LIMIT_BYTES
    )


def _worker_request(
    path: str,
    data: bytes | None = None,
    content_type: str | None = None,
    timeout: int = 5,
    extra_headers: dict[str, str] | None = None,
):
    token = settings.AI_TEACHER_VOICE_WORKER_TOKEN.strip()
    try:
        parsed = urllib.parse.urlsplit(settings.AI_TEACHER_VOICE_WORKER_URL.strip())
        port = parsed.port
    except ValueError:
        raise _error(503, "VOICE_WORKER_UNAVAILABLE") from None
    if (
        not token
        or parsed.scheme != "http"
        or parsed.hostname != "127.0.0.1"
        or (port is not None and not 1 <= port <= 65535)
        or parsed.username is not None
        or parsed.password is not None
        or parsed.path not in {"", "/"}
        or parsed.query
        or parsed.fragment
    ):
        raise _error(503, "VOICE_WORKER_UNAVAILABLE")
    url = settings.AI_TEACHER_VOICE_WORKER_URL.rstrip("/") + path
    headers = {"Authorization": f"Bearer {token}"}
    if content_type:
        headers["Content-Type"] = content_type
    if extra_headers:
        headers.update(extra_headers)
    request = urllib.request.Request(url, data=data, headers=headers, method="POST" if data is not None else "GET")
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirectHandler)
        with opener.open(request, timeout=timeout) as response:
            return response.status, response.headers.get_content_type(), response.read(MAX_TTS_AUDIO_BYTES + 1)
    except urllib.error.HTTPError as exc:
        try:
            payload = json.loads(exc.read(4096).decode("utf-8"))
            detail = payload.get("detail", "VOICE_WORKER_ERROR")
        except (ValueError, UnicodeDecodeError):
            detail = "VOICE_WORKER_ERROR"
        if exc.code == 401:
            raise _error(503, "VOICE_WORKER_UNAVAILABLE") from None
        raise _error(exc.code, detail if isinstance(detail, str) else "VOICE_WORKER_ERROR") from None
    except (urllib.error.URLError, TimeoutError, OSError):
        raise _error(503, "VOICE_WORKER_UNAVAILABLE") from None


def worker_status() -> dict:
    _, _, body = _worker_request("/internal/status")
    try:
        result = json.loads(body.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        raise _error(503, "VOICE_WORKER_INVALID_RESPONSE") from None
    if not isinstance(result, dict):
        raise _error(503, "VOICE_WORKER_INVALID_RESPONSE")
    return result


def worker_languages() -> dict:
    _, _, body = _worker_request("/internal/languages")
    try:
        result = json.loads(body.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        raise _error(503, "VOICE_WORKER_INVALID_RESPONSE") from None
    if not isinstance(result, dict) or not isinstance(result.get("languages"), dict):
        raise _error(503, "VOICE_WORKER_INVALID_RESPONSE")
    return result


def worker_transcribe(user_id, data: bytes, mime: str | None, language: str) -> dict:
    if language not in {"auto", "de", "uz"}:
        raise _error(422, "VOICE_LANGUAGE_INVALID")
    _, _, body = _worker_request(
        "/internal/transcribe",
        data,
        mime or "application/octet-stream",
        timeout=WHISPER_TIMEOUT_SECONDS + 15,
        extra_headers={"X-Vizu-Voice-User": str(user_id), "X-Vizu-Voice-Language": language},
    )
    return _decode_worker_transcript(body)


def _decode_worker_transcript(body: bytes) -> dict:
    try:
        result = json.loads(body.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        raise _error(503, "VOICE_WORKER_INVALID_RESPONSE") from None
    if (
        not isinstance(result, dict)
        or not isinstance(result.get("text"), str)
        or len(result["text"]) > MAX_TEXT_CHARS
        or result.get("language") not in {"de", "uz"}
        or (result.get("confidence") is not None and not isinstance(result.get("confidence"), (int, float)))
    ):
        raise _error(503, "VOICE_WORKER_INVALID_RESPONSE")
    return {"text": result["text"], "language": result["language"], "confidence": result.get("confidence")}


def worker_speak(user_id, text: str, language: str) -> tuple[bytes, str]:
    if language not in {"de", "uz"} or not text or len(text) > MAX_SPEAK_CHARS:
        raise _error(422, "VOICE_SETTINGS_INVALID")
    body = json.dumps({"user_id": str(user_id), "text": text, "language": language}, ensure_ascii=False).encode("utf-8")
    _, content_type, data = _worker_request("/internal/speak", body, "application/json", timeout=30)
    if not data or len(data) > MAX_TTS_AUDIO_BYTES:
        raise _error(503, "VOICE_WORKER_INVALID_RESPONSE")
    return data, content_type or "audio/wav"


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, response, code, message, headers, new_url):
        return None


def _release_inference() -> None:
    global _inference_active
    with _inference_condition:
        _inference_active = False
        _inference_condition.notify(1)


def _to_bounded_pcm(data: bytes, mime: str) -> bytes:
    if mime == "audio/wav":
        info = audio.wav_info(data)
        if info and info[3] > MAX_AUDIO_SECONDS:
            raise _error(413, "AUDIO_TOO_LONG")
        if info and info[:3] == (1, vosk_stt.RATE, 16):
            try:
                with wave.open(BytesIO(data), "rb") as wav:
                    pcm = wav.readframes(wav.getnframes())
            except (wave.Error, EOFError):
                raise _error(415, "AUDIO_FORMAT_UNSUPPORTED") from None
            if len(pcm) > MAX_AUDIO_SECONDS * vosk_stt.RATE * 2:
                raise _error(413, "AUDIO_TOO_LONG")
            return pcm

    executable = os.environ.get("FFMPEG_BIN") or shutil.which("ffmpeg")
    if not executable:
        raise _error(415, "AUDIO_FORMAT_UNSUPPORTED")
    try:
        result = subprocess.run(
            [
                executable, "-v", "error", "-i", "pipe:0", "-t",
                str(MAX_AUDIO_SECONDS + 0.01), "-f", "s16le", "-ac", "1",
                "-ar", str(vosk_stt.RATE), "pipe:1",
            ],
            input=data,
            capture_output=True,
            timeout=15,
            check=False,
        )
    except subprocess.TimeoutExpired:
        raise _error(503, "VOICE_AUDIO_CONVERSION_TIMEOUT") from None
    except OSError:
        raise _error(503, "VOICE_AUDIO_CONVERSION_UNAVAILABLE") from None
    max_pcm_bytes = int((MAX_AUDIO_SECONDS + 0.01) * vosk_stt.RATE * 2)
    if result.returncode != 0 or not result.stdout:
        raise _error(415, "AUDIO_FORMAT_UNSUPPORTED")
    if len(result.stdout) > max_pcm_bytes:
        raise _error(413, "AUDIO_TOO_LONG")
    return result.stdout


def _whisper_executable() -> str | None:
    configured = settings.AI_TEACHER_VOICE_WHISPER_CPP_BIN.strip()
    return (configured if Path(configured).is_file() else shutil.which(configured)) if configured else shutil.which("whisper-cli")


def _whisper_ready() -> bool:
    executable = _whisper_executable()
    model = settings.AI_TEACHER_VOICE_WHISPER_MODEL.strip()
    if not executable or not model or not Path(executable).is_file() or not Path(model).is_file():
        return False
    if Path(model).name.lower().endswith(".en.bin"):
        return False
    try:
        model_bytes = Path(model).stat().st_size
        return 0 < model_bytes <= MAX_WHISPER_MODEL_BYTES
    except OSError:
        return False


_UZBEK_STT_REQUIRED_FILES = ("model.bin", "config.json", "tokenizer.json", "vocabulary.json")
_LANGUAGE_ID_REQUIRED_FILES = (
    "classifier.ckpt",
    "embedding_model.ckpt",
    "hyperparams.yaml",
    "label_encoder.txt",
)


def _configured_model_ready(setting_name: str, required_files: tuple[str, ...], max_bytes: int) -> bool:
    configured = getattr(settings, setting_name).strip()
    if not configured:
        return False
    model_dir = Path(configured)
    if not model_dir.is_dir():
        return False
    try:
        model_bytes = 0
        for relative_path in required_files:
            asset = model_dir / relative_path
            if not asset.is_file():
                return False
            model_bytes += asset.stat().st_size
        return 0 < model_bytes <= max_bytes
    except OSError:
        return False


def _uzbek_stt_ready() -> bool:
    return (
        _configured_model_ready(
            "AI_TEACHER_VOICE_UZBEK_MODEL_DIR",
            _UZBEK_STT_REQUIRED_FILES,
            MAX_UZBEK_MODEL_BYTES,
        )
        and find_spec("faster_whisper") is not None
    )


def _language_id_ready() -> bool:
    return (
        _configured_model_ready(
            "AI_TEACHER_VOICE_LANGUAGE_ID_MODEL_DIR",
            _LANGUAGE_ID_REQUIRED_FILES,
            MAX_LANGUAGE_ID_MODEL_BYTES,
        )
        and find_spec("speechbrain") is not None
        and find_spec("torch") is not None
    )


def _get_language_id_model():
    global _language_id_model, _language_id_model_path
    model_dir = Path(settings.AI_TEACHER_VOICE_LANGUAGE_ID_MODEL_DIR.strip())
    if not _language_id_ready():
        raise _error(503, "VOICE_LANGUAGE_UNAVAILABLE")
    with _language_id_lock:
        if _language_id_model is None or _language_id_model_path != model_dir:
            try:
                os.environ["HF_HUB_OFFLINE"] = "1"
                os.environ["TRANSFORMERS_OFFLINE"] = "1"
                import torch
                from speechbrain.inference.classifiers import EncoderClassifier
                from speechbrain.inference.interfaces import pretrained_from_hparams
                from speechbrain.utils.fetching import LocalStrategy

                torch.set_num_threads(2)
                _language_id_model = pretrained_from_hparams(
                    cls=EncoderClassifier,
                    source=str(model_dir),
                    hparams_file="hyperparams.yaml",
                    savedir=str(model_dir),
                    overrides={"pretrained_path": str(model_dir)},
                    run_opts={"device": "cpu"},
                    local_strategy=LocalStrategy.NO_LINK,
                )
                _language_id_model_path = model_dir
            except (ImportError, KeyError, OSError, RuntimeError, TypeError, ValueError) as exc:
                log.warning("offline voice language-ID model failed to load (%s)", type(exc).__name__)
                raise _error(503, "VOICE_LANGUAGE_ID_UNAVAILABLE") from None
    return _language_id_model


def _detect_audio_language(pcm: bytes) -> tuple[str, float]:
    if not pcm or len(pcm) % 2:
        raise _error(422, "VOICE_NOT_UNDERSTOOD")
    if not _language_id_ready():
        raise _error(503, "VOICE_LANGUAGE_UNAVAILABLE")
    try:
        import numpy as np
        import torch

        samples = np.frombuffer(pcm, dtype="<i2").astype(np.float32) / 32768.0
        model = _get_language_id_model()
        _ensure_memory_headroom()
        with torch.inference_mode():
            _, score, _, labels = model.classify_batch(torch.from_numpy(samples).unsqueeze(0))
        confidence = float(score[0].exp().item())
        language = labels[0].split(":", 1)[0].strip().lower()
    except HTTPException:
        raise
    except (ImportError, OSError, RuntimeError, TypeError, ValueError, IndexError) as exc:
        log.warning("offline voice language detection failed (%s)", type(exc).__name__)
        raise _error(503, "VOICE_LANGUAGE_ID_UNAVAILABLE") from None
    if language not in {"de", "uz"} or confidence < LANGUAGE_ID_CONFIDENCE_MIN:
        raise _error(422, "VOICE_LANGUAGE_UNDETERMINED")
    return language, confidence


def _uzbek_whisper_transcribe(pcm: bytes) -> str:
    if not _uzbek_stt_ready():
        raise _error(503, "VOICE_LANGUAGE_UNAVAILABLE")
    model_dir = settings.AI_TEACHER_VOICE_UZBEK_MODEL_DIR.strip()
    script = Path(__file__).with_name("voice_stt_worker.py")
    environment = {
        name: os.environ[name]
        for name in ("PATH", "SYSTEMROOT", "WINDIR", "TEMP", "TMP")
        if name in os.environ
    }
    environment.update(
        {
            "HF_HUB_OFFLINE": "1",
            "TRANSFORMERS_OFFLINE": "1",
            "PYTHONIOENCODING": "utf-8",
        }
    )
    try:
        result = subprocess.run(
            [sys.executable, "-B", str(script), model_dir],
            input=pcm,
            capture_output=True,
            timeout=WHISPER_TIMEOUT_SECONDS,
            check=False,
            env=environment,
        )
    except subprocess.TimeoutExpired:
        raise _error(503, "VOICE_STT_TIMEOUT") from None
    except OSError:
        raise _error(503, "VOICE_STT_UNAVAILABLE") from None
    if result.returncode != 0:
        log.warning("offline Uzbek Whisper worker failed with exit code %s", result.returncode)
        raise _error(503, "VOICE_STT_UNAVAILABLE")
    if len(result.stdout) > MAX_TEXT_CHARS * 4:
        raise _error(503, "VOICE_STT_UNAVAILABLE")
    try:
        text = result.stdout.decode("utf-8").strip()
    except UnicodeDecodeError:
        raise _error(503, "VOICE_STT_UNAVAILABLE") from None
    if not text:
        raise _error(422, "VOICE_NOT_UNDERSTOOD")
    return text[:MAX_TEXT_CHARS]


def _espeak_executable() -> str | None:
    configured = settings.AI_TEACHER_VOICE_ESPEAK_NG_BIN.strip()
    return (configured if Path(configured).is_file() else shutil.which(configured)) if configured else shutil.which("espeak-ng")


def _espeak_uzbek_ready() -> bool:
    executable = _espeak_executable()
    if not executable:
        return False
    try:
        result = subprocess.run([executable, "--voices=uz"], capture_output=True, text=True, timeout=3, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return False
    return result.returncode == 0 and any("uz" in line.split() for line in result.stdout.splitlines())


def _gapiring_path() -> Path | None:
    configured = settings.AI_TEACHER_VOICE_GAPIRING_MODEL_DIR.strip()
    return Path(configured) if configured else None


_GAPIRING_REQUIRED_FILES = (
    "bundle.json",
    "flow_lm_flow_int8.onnx",
    "flow_lm_main_int8.onnx",
    "mimi_decoder_int8.onnx",
    "text_conditioner_int8.onnx",
    "tokenizer.json",
    "voices/f1.npy",
    "voices/m1.npy",
)


def _gapiring_uzbek_ready() -> bool:
    model_dir = _gapiring_path()
    if model_dir is None or not model_dir.is_dir():
        return False
    try:
        model_bytes = 0
        for relative_path in _GAPIRING_REQUIRED_FILES:
            asset = model_dir / relative_path
            if not asset.is_file():
                return False
            model_bytes += asset.stat().st_size
        if not 0 < model_bytes <= MAX_GAPIRING_MODEL_BYTES:
            return False
        from gapiring import Gapiring  # noqa: F401
    except (ImportError, OSError):
        return False
    return True


def _get_gapiring_model():
    global _gapiring_model, _gapiring_model_path
    model_dir = _gapiring_path()
    if model_dir is None:
        raise _error(503, "VOICE_TTS_UNAVAILABLE")
    with _gapiring_lock:
        if _gapiring_model is None or _gapiring_model_path != model_dir:
            try:
                from gapiring import Gapiring

                _gapiring_model = Gapiring(
                    "edge", path=model_dir, threads=2, normalize="literary"
                )
                _gapiring_model_path = model_dir
            except Exception as exc:
                log.warning("offline Gapiring model failed to load (%s)", type(exc).__name__)
                raise _error(503, "VOICE_TTS_UNAVAILABLE") from None
        return _gapiring_model


def _synthesize_gapiring(text: str) -> bytes:
    if not _gapiring_uzbek_ready():
        raise _error(503, "VOICE_TTS_UNAVAILABLE")
    try:
        import numpy as np

        samples = _get_gapiring_model().speak(
            text[:MAX_SPEAK_CHARS], voice="f1", role="assistant", manner="neutral"
        )
        if samples.size == 0:
            raise ValueError("empty synthesis")
        output = BytesIO()
        with wave.open(output, "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(24_000)
            wav.writeframes((np.clip(samples, -1, 1) * 32767).astype("<i2").tobytes())
        return output.getvalue()
    except HTTPException:
        raise
    except Exception as exc:
        log.warning("offline Gapiring synthesis failed (%s)", type(exc).__name__)
        raise _error(503, "VOICE_TTS_UNAVAILABLE") from None


def languages() -> dict:
    whisper_ready = _whisper_ready()
    vosk_ready = vosk_stt.available()
    piper_ready = local_tts.available()
    uzbek_stt_ready = _uzbek_stt_ready()
    language_id_ready = _language_id_ready()
    uzbek_tts_ready = _gapiring_uzbek_ready() or _espeak_uzbek_ready()
    german_stt_ready = vosk_ready or whisper_ready
    return {
        "auto": {
            "stt": language_id_ready and german_stt_ready and uzbek_stt_ready,
            "tts": False,
            "detection": language_id_ready,
        },
        "de": {"stt": german_stt_ready, "tts": piper_ready, "verified": vosk_ready},
        "uz": {"stt": uzbek_stt_ready, "tts": uzbek_tts_ready, "verified": False},
    }


def status() -> dict:
    capabilities = languages()
    vosk_ready = capabilities["de"]["verified"]
    piper_ready = capabilities["de"]["tts"]
    gapiring_ready = _gapiring_uzbek_ready()
    whisper_model = settings.AI_TEACHER_VOICE_WHISPER_MODEL.strip()
    uzbek_model = settings.AI_TEACHER_VOICE_UZBEK_MODEL_DIR.strip()
    language_id_model = settings.AI_TEACHER_VOICE_LANGUAGE_ID_MODEL_DIR.strip()
    try:
        whisper_model_bytes = Path(whisper_model).stat().st_size if _whisper_ready() else None
    except OSError:
        whisper_model_bytes = None
    try:
        uzbek_model_bytes = (Path(uzbek_model) / "model.bin").stat().st_size if _uzbek_stt_ready() else None
    except OSError:
        uzbek_model_bytes = None
    try:
        language_id_model_bytes = (
            sum((Path(language_id_model) / name).stat().st_size for name in _LANGUAGE_ID_REQUIRED_FILES)
            if _language_id_ready()
            else None
        )
    except OSError:
        language_id_model_bytes = None
    rss_bytes = _process_rss_bytes()
    return {
        "mode": "offline",
        "external_ai": False,
        "stt": {
            "german": {
                "available": capabilities["de"]["stt"],
                "provider": "vosk" if vosk_ready else ("whisper.cpp" if _whisper_ready() else None),
            },
            "uzbek": {
                "available": capabilities["uz"]["stt"],
                "provider": "faster-whisper" if capabilities["uz"]["stt"] else None,
                "verified": False,
            },
            "automatic_language_detection": capabilities["auto"]["stt"],
        },
        "tts": {
            "german": {"available": piper_ready, "provider": "piper" if piper_ready else None},
            "uzbek": {
                "available": capabilities["uz"]["tts"],
                "provider": "gapiring" if gapiring_ready else ("espeak-ng" if capabilities["uz"]["tts"] else None),
                "verified": False,
            },
        },
        "limits": {
            "max_audio_bytes": MAX_AUDIO_BYTES,
            "max_audio_seconds": MAX_AUDIO_SECONDS,
            "max_concurrent_inference_per_worker": MAX_INFERENCE_CONCURRENT,
            "max_queued_inference_per_worker": MAX_INFERENCE_QUEUE,
            "inference_queue_wait_seconds": INFERENCE_WAIT_SECONDS,
            "memory_limit_mb": MEMORY_LIMIT_BYTES // (1024 * 1024),
            "memory_limit_enforced": _cgroup_memory_limits_enforced(),
            "cgroup_memory_monitoring_available": _cgroup_memory_value("memory.current") is not None,
            "cgroup_memory_current_mb": (
                round(_cgroup_memory_value("memory.current") / (1024 * 1024), 1)
                if _cgroup_memory_value("memory.current") is not None else None
            ),
            "cgroup_memory_peak_mb": (
                round(_cgroup_memory_value("memory.peak") / (1024 * 1024), 1)
                if _cgroup_memory_value("memory.peak") is not None else None
            ),
            "memory_monitoring_available": rss_bytes is not None,
            "process_rss_mb": round(rss_bytes / (1024 * 1024), 1) if rss_bytes is not None else None,
            "memory_admission_limit_mb": MEMORY_ADMISSION_LIMIT_BYTES // (1024 * 1024),
            "whisper_model_max_bytes": MAX_WHISPER_MODEL_BYTES,
            "whisper_model_bytes": whisper_model_bytes,
            "uzbek_model_max_bytes": MAX_UZBEK_MODEL_BYTES,
            "uzbek_model_bytes": uzbek_model_bytes,
            "language_id_model_max_bytes": MAX_LANGUAGE_ID_MODEL_BYTES,
            "language_id_model_bytes": language_id_model_bytes,
        },
    }


def _whisper_transcribe(pcm: bytes, language: str) -> str:
    executable = _whisper_executable()
    model = settings.AI_TEACHER_VOICE_WHISPER_MODEL.strip()
    if not executable or not model or not Path(executable).is_file() or not Path(model).is_file():
        raise _error(503, "VOICE_LANGUAGE_UNAVAILABLE")
    with tempfile.TemporaryDirectory(prefix="vizu-voice-") as temp_dir:
        source = Path(temp_dir) / "recording.wav"
        output = Path(temp_dir) / "transcript"
        with wave.open(str(source), "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(vosk_stt.RATE)
            wav.writeframes(pcm)
        command = [
            executable, "-m", model, "-f", str(source), "-t", "2", "-l", language,
            "-nt", "-otxt", "-of", str(output), "-np",
        ]
        try:
            result = subprocess.run(command, stdin=subprocess.DEVNULL, capture_output=True, timeout=WHISPER_TIMEOUT_SECONDS, check=False)
        except subprocess.TimeoutExpired:
            raise _error(503, "VOICE_STT_TIMEOUT") from None
        except OSError:
            raise _error(503, "VOICE_STT_UNAVAILABLE") from None
        transcript = Path(str(output) + ".txt")
        if result.returncode != 0:
            log.warning("offline whisper.cpp failed with exit code %s", result.returncode)
            raise _error(503, "VOICE_STT_UNAVAILABLE")
        if not transcript.is_file():
            raise _error(503, "VOICE_STT_UNAVAILABLE")
        try:
            text = transcript.read_text(encoding="utf-8").strip()
        except (OSError, UnicodeDecodeError):
            raise _error(503, "VOICE_STT_UNAVAILABLE") from None
        if not text:
            raise _error(422, "VOICE_NOT_UNDERSTOOD")
        return text[:MAX_TEXT_CHARS]


def transcribe(user_id, data: bytes, mime: str | None, language: str) -> dict:
    _throttle(user_id, "transcribe")
    if language not in {"auto", "de", "uz"}:
        raise _error(422, "VOICE_LANGUAGE_INVALID")
    canonical, duration = audio.check_upload(data, mime)
    if duration is not None and duration > MAX_AUDIO_SECONDS:
        raise _error(413, "AUDIO_TOO_LONG")
    _acquire_inference()
    try:
        try:
            pcm = _to_bounded_pcm(data, canonical)
        except vosk_stt.VoskError:
            raise _error(415, "AUDIO_FORMAT_UNSUPPORTED") from None
        if not pcm:
            raise _error(422, "VOICE_NOT_UNDERSTOOD")
        if len(pcm) > MAX_AUDIO_SECONDS * vosk_stt.RATE * 2:
            raise _error(413, "AUDIO_TOO_LONG")
        detected_language = language
        detection_confidence = None
        if language == "auto":
            detected_language, detection_confidence = _detect_audio_language(pcm)
        if detected_language == "de":
            if not vosk_stt.available():
                if not _whisper_ready():
                    raise _error(503, "VOICE_LANGUAGE_UNAVAILABLE")
                text = _whisper_transcribe(pcm, "de")
                confidence = None
            else:
                try:
                    result = vosk_stt.transcribe_pcm(pcm)
                except (vosk_stt.VoskError, OSError, RuntimeError):
                    log.warning("offline Vosk recognition failed")
                    raise _error(503, "VOICE_STT_UNAVAILABLE") from None
                text = result.text.strip()
                confidence = result.confidence
        else:
            text = _uzbek_whisper_transcribe(pcm)
            confidence = detection_confidence
    finally:
        _release_inference()
    if not text:
        raise _error(422, "VOICE_NOT_UNDERSTOOD")
    return {"text": text, "language": detected_language, "confidence": confidence}


def ask(db, user, question: str, response_language: str, previous_topic: str | None) -> dict:
    _throttle(user.id, "ask")
    text = " ".join((question or "").replace("\r", "").split()).strip()
    if not text or len(text) > MAX_TEXT_CHARS:
        raise _error(422, "AI_TEACHER_MESSAGE")
    if response_language not in {"auto", "de", "uz"}:
        raise _error(422, "VOICE_LANGUAGE_INVALID")
    if previous_topic and not voice_knowledge.topic_exists(previous_topic, db):
        raise _error(422, "VOICE_TOPIC_INVALID")
    day = service.today()
    if not service.reserve(db, user.id, day):
        raise _error(429, "AI_TEACHER_LIMIT")
    try:
        result = voice_knowledge.answer(text, response_language, previous_topic, db)
    except Exception:
        service.release(db, user.id, day)
        raise
    return {**result, "usage": service.usage(db, user)}


def _synthesize_espeak(text: str) -> bytes:
    executable = _espeak_executable()
    if not executable or not _espeak_uzbek_ready():
        raise _error(503, "VOICE_TTS_UNAVAILABLE")
    try:
        result = subprocess.run(
            [executable, "-v", "uz", "-s", "165", "--stdout", text],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=15,
            check=False,
        )
    except subprocess.TimeoutExpired:
        raise _error(503, "VOICE_TTS_TIMEOUT") from None
    except OSError:
        raise _error(503, "VOICE_TTS_UNAVAILABLE") from None
    if result.returncode != 0 or len(result.stdout) < 100:
        raise _error(503, "VOICE_TTS_UNAVAILABLE")
    return result.stdout


def speak(user_id, text: str, language: str) -> tuple[bytes, str]:
    _throttle(user_id, "speak")
    phrase = " ".join((text or "").split()).strip()
    if not phrase or len(phrase) > MAX_SPEAK_CHARS:
        raise _error(422, "VOICE_TEXT_INVALID")
    if language not in {"de", "uz"}:
        raise _error(422, "VOICE_SETTINGS_INVALID")
    _acquire_inference()
    try:
        if language == "de":
            if not local_tts.available():
                raise _error(503, "VOICE_TTS_UNAVAILABLE")
            try:
                data = local_tts.synthesize(phrase, slow=False)
            except local_tts.LocalTtsError:
                log.warning("offline Piper synthesis failed")
                raise _error(503, "VOICE_TTS_UNAVAILABLE") from None
        else:
            data = _synthesize_gapiring(phrase) if _gapiring_uzbek_ready() else _synthesize_espeak(phrase)
    finally:
        _release_inference()
    if len(data) > MAX_TTS_AUDIO_BYTES:
        raise _error(413, "VOICE_TTS_AUDIO_TOO_LARGE")
    return data, "audio/wav"


def feedback(user_id, topic: str, helpful: bool, reason: str | None, db=None) -> dict:
    _throttle(user_id, "feedback")
    if not voice_knowledge.topic_exists(topic, db) or reason not in {None, "incorrect", "unclear", "voice", "other"}:
        raise _error(422, "VOICE_FEEDBACK_INVALID")
    log.info("voice tutor feedback topic=%s helpful=%s reason=%s", topic, helpful, reason or "none")
    return {"accepted": True}
