from __future__ import annotations
import io
import os
from pathlib import Path
from .midi import BEND_RANGE
import mido

AUDIO_TYPES = {"wav": "audio/wav", "mp3": "audio/mpeg"}
SAMPLE_RATE = 24000  # these instruments have almost no sound above 12 kHz


def find_soundfont() -> str | None:
    """SOUNDFONT env var, then ./soundfonts/*.sf2, then the small GM SoundFont
    that ships inside the `pretty_midi` package (works with zero setup)."""
    env = os.environ.get("SOUNDFONT")
    if env and os.path.exists(env):
        return env
    local = sorted((Path(__file__).parent / "soundfonts").glob("*.sf[23]"))
    if local:
        return str(local[0])
    try:
        import pretty_midi

        bundled = Path(pretty_midi.__file__).parent / "TimGM6mb.sf2"
        if bundled.exists():
            return str(bundled)
    except ImportError:
        pass
    return None


def audio_available() -> bool:
    try:
        import numpy  # noqa: F401
        import soundfile  # noqa: F401
        import tinysoundfont  # noqa: F401
    except ImportError:
        return False
    return find_soundfont() is not None


def render_audio(midi_bytes: bytes, fmt: str = "wav") -> bytes:
    """Synthesize MIDI bytes to wav/mp3 bytes."""
    if fmt not in AUDIO_TYPES:
        raise ValueError(f"unknown format {fmt!r}; choose from {list(AUDIO_TYPES)}")
    if not audio_available():
        raise RuntimeError(
            "audio rendering needs: pip install numpy soundfile pretty_midi && "
            "pip install --no-deps tinysoundfont  (or set SOUNDFONT to a .sf2 file)"
        )
    import numpy as np
    import soundfile as sf
    import tinysoundfont

    synth = tinysoundfont.Synth(samplerate=SAMPLE_RATE)
    sfid = synth.sfload(find_soundfont())
    for ch in range(16):
        synth.pitchbend_range(ch, float(BEND_RANGE))

    chunks, done, now = [], 0, 0.0

    def advance(to_seconds: float) -> None:
        nonlocal done
        target = round(to_seconds * SAMPLE_RATE)
        if target > done:
            chunks.append(
                np.frombuffer(synth.generate(target - done), dtype=np.float32)
                .reshape(-1, 2)
                .copy()
            )
            done = target

    for msg in mido.MidiFile(
        file=io.BytesIO(midi_bytes)
    ):  # merged, delta time in seconds
        now += msg.time
        advance(now)
        if msg.type == "program_change":
            synth.program_select(msg.channel, sfid, 0, msg.program)
        elif msg.type == "note_on" and msg.velocity > 0:
            synth.noteon(msg.channel, msg.note, msg.velocity)
        elif msg.type in ("note_off", "note_on"):
            synth.noteoff(msg.channel, msg.note)
        elif msg.type == "pitchwheel":
            synth.pitchbend(msg.channel, msg.pitch + 8192)
        elif msg.type == "control_change":
            synth.control_change(msg.channel, msg.control, msg.value)
    advance(now + 2.0)  # let the last note ring out

    audio = np.concatenate(chunks).mean(axis=1)  # mono: both sides are the same
    peak = float(np.abs(audio).max()) or 1.0
    audio = audio * (0.9 / peak)  # normalise so every instrument has a sensible level

    buf = io.BytesIO()
    fmt_args = {"wav": ("WAV", "PCM_16"), "mp3": ("MP3", None)}[fmt]
    sf.write(buf, audio, SAMPLE_RATE, format=fmt_args[0], subtype=fmt_args[1])
    return buf.getvalue()
