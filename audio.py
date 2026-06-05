"""Cross-platform audio playback for alarm notifications."""

from __future__ import annotations

import math
import platform
import struct
import subprocess
import sys
import wave
from pathlib import Path

PACKAGE_DIR: Path = Path(__file__).resolve().parent
BUNDLED_MP3: Path = PACKAGE_DIR / "beep.mp3"
GENERATED_WAV: Path = Path.home() / ".alarm_clock" / "beep.wav"


def generate_beep_wav(path: Path, duration: float = 1.0, frequency: float = 880.0) -> Path:
    """Generate a simple sine-wave beep WAV file at the given path."""
    path.parent.mkdir(parents=True, exist_ok=True)
    sample_rate = 44100
    n_samples = int(sample_rate * duration)

    with wave.open(str(path), "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        for i in range(n_samples):
            t = i / sample_rate
            envelope = 1.0
            fade = int(0.05 * sample_rate)
            if i < fade:
                envelope = i / fade
            elif i > n_samples - fade:
                envelope = (n_samples - i) / fade
            value = int(
                32767 * 0.6 * envelope * math.sin(2 * math.pi * frequency * t)
            )
            wf.writeframes(struct.pack("<h", value))

    return path


def get_sound_path() -> Path:
    """Return the best available sound file path (bundled MP3 or generated WAV)."""
    if BUNDLED_MP3.is_file():
        return BUNDLED_MP3
    if not GENERATED_WAV.is_file():
        generate_beep_wav(GENERATED_WAV)
    return GENERATED_WAV


def _play_with_playsound(sound_path: Path) -> bool:
    """Attempt playback via the playsound library."""
    try:
        from playsound import playsound  # type: ignore[import-untyped]

        playsound(str(sound_path))
        return True
    except Exception:
        return False


def _play_with_subprocess(sound_path: Path) -> bool:
    """Attempt playback via a system audio player."""
    system = platform.system()
    try:
        if system == "Darwin":
            subprocess.run(
                ["afplay", str(sound_path)],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            return True
        if system == "Linux":
            subprocess.run(
                ["aplay", str(sound_path)],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            return True
        if system == "Windows":
            subprocess.run(
                ["start", "", str(sound_path)],
                check=True,
                shell=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            return True
    except (OSError, subprocess.CalledProcessError):
        pass
    return False


def play_alarm_sound() -> None:
    """Play the alarm sound using the best available method; never raises."""
    sound_path = get_sound_path()

    if _play_with_playsound(sound_path):
        return
    if _play_with_subprocess(sound_path):
        return

    print("🔔 (Audio unavailable — using terminal bell only)", file=sys.stderr)
    sys.stdout.write("\a")
    sys.stdout.flush()
