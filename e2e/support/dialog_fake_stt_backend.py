"""LOCAL E2E ONLY - starts the real FastAPI app for `e2e/tests/dialog-voice.spec.ts` with the paid providers replaced:

    * speech-to-text answers from a JSON control file (`DIALOG_STT_CONTROL`: {"text": "...", "confidence": 0.95} or {"error": true}); every call is appended to `<control>.log`
      with what the backend really received (bytes, RIFF/WAVE header, peak amplitude), so the test can prove that a REAL recording reached the server;
    * server text-to-speech is switched off (the room falls back to the browser voice) and every provider key is blanked, so no paid API can be called.

Everything else (routing, auth, multipart parsing, audio validation, the dialog engine, the database) is the production code. Usage (PowerShell, env of the e2e stack already set):

    $env:DIALOG_STT_CONTROL = "D:\\vz_tmp\\work\\dg_stt_control.json"; python e2e/support/dialog_fake_stt_backend.py
"""

import json
import os
import struct
import sys
from pathlib import Path

for name in ("GEMINI_API_KEY", "OPENAI_API_KEY", "GROQ_API_KEY", "GOOGLE_TTS_API_KEY", "AZURE_SPEECH_KEY", "ANTHROPIC_API_KEY"):
    os.environ[name] = ""
os.environ["DIALOG_TTS_PROVIDER"] = "browser"
os.environ["DIALOG_PRONUNCIATION_PROVIDER"] = "none"

control = os.environ.get("DIALOG_STT_CONTROL")
if not control:
    sys.exit("DIALOG_STT_CONTROL is not set")
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))

from app.services.dialog import providers  # noqa: E402


def _peak(data: bytes) -> int:
    """Largest absolute 16-bit sample of a PCM WAV (0 = silence)."""
    if data[:4] != b"RIFF":
        return -1
    pos = data.find(b"data")
    pcm = data[pos + 8:]
    count = len(pcm) // 2
    return max((abs(v) for v in struct.unpack(f"<{count}h", pcm[: count * 2])), default=0)


def fake_transcribe(data: bytes, mime: str, chosen: str = "") -> providers.Heard:
    cfg = json.loads(Path(control).read_text(encoding="utf-8"))
    entry = {"bytes": len(data), "mime": mime, "head": data[:4].decode("latin1"), "peak": _peak(data), "error": bool(cfg.get("error"))}
    with open(control + ".log", "a", encoding="utf-8") as log:
        log.write(json.dumps(entry) + "\n")
    if cfg.get("error"):
        raise providers.ProviderError("fake STT is switched to the error state")
    return providers.Heard(cfg["text"], cfg.get("confidence", 0.95), "fake:e2e", None)


providers.transcribe = fake_transcribe

import uvicorn  # noqa: E402
from app.main import app  # noqa: E402

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=int(os.environ.get("PORT", "8000")))
