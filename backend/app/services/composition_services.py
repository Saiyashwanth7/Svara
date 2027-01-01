from threading import BoundedSemaphore

from app.exceptions.music import AudioBusy, AudioUnavailable, TuneTooLong
from app.music.audio import audio_available, render_audio
from app.music.entities import Composition
from app.music.generator import generate
from app.music.midi import build_midi
from app.schema.music import CompositionParams, TuneParams

# Audio is held in memory while it is made, so long tunes and many renders at
# once could crash a small server.
MAX_SECONDS = 120
MAX_RENDERS = 2
RENDER_WAIT_SECONDS = 10

_render_slots = BoundedSemaphore(MAX_RENDERS)


def compose_tune(params: CompositionParams) -> Composition:
    return generate(
        params.raga.value,
        cycles=params.cycles,
        tala=params.tala.value,
        seed=params.seed,
        temperature=params.temperature,
        style=params.style.value,
    )


def render_tune(params: TuneParams) -> tuple[Composition, bytes]:
    """Compose a tune and turn it into audio. Returns the tune and the file."""
    if not audio_available():
        raise AudioUnavailable()

    tune = compose_tune(params)
    bpm = params.bpm or tune.suggested_bpm
    if tune.total_beats * 60 / bpm > MAX_SECONDS:
        raise TuneTooLong()

    if not _render_slots.acquire(timeout=RENDER_WAIT_SECONDS):
        raise AudioBusy()
    try:
        midi = build_midi(
            tune,
            sa=params.sa,
            bpm=bpm,
            instrument=params.instrument.value,
            drone=params.drone,
            gamaka=params.gamaka,
        )
        return tune, render_audio(midi, params.format.value)
    finally:
        _render_slots.release()
