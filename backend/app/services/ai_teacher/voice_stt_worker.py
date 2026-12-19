"""Isolated stdin/stdout adapter for local Uzbek Whisper inference."""

import sys

import numpy as np
from faster_whisper import WhisperModel


def main() -> int:
    if len(sys.argv) != 2:
        return 2
    pcm = sys.stdin.buffer.read()
    if not pcm or len(pcm) % 2 or len(pcm) > 30 * 16_000 * 2:
        return 2
    audio = np.frombuffer(pcm, dtype="<i2").astype(np.float32) / 32768.0
    model = WhisperModel(
        sys.argv[1],
        device="cpu",
        compute_type="int8",
        cpu_threads=2,
        num_workers=1,
        local_files_only=True,
    )
    segments, _ = model.transcribe(
        audio,
        language="uz",
        task="transcribe",
        beam_size=5,
        vad_filter=False,
        condition_on_previous_text=False,
        temperature=0,
    )
    text = " ".join(segment.text.strip() for segment in segments).strip()
    if not text:
        return 1
    sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
