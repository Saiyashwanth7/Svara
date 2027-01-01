"""Musical rules every generated tune must follow."""

import io
from collections import Counter

import mido
import pytest

from app.music.audio import render_audio
from app.music.constants import HIGH, LOW, TALAS
from app.music.generator import generate
from app.music.midi import INSTRUMENTS, build_midi
from app.music.raga import RAGAS
from app.music.styles import STYLES

SEEDS = range(20)


@pytest.mark.parametrize("style", STYLES)
@pytest.mark.parametrize("tala", TALAS)
@pytest.mark.parametrize("raga_key", RAGAS)
def test_every_tune_follows_the_raga(raga_key, tala, style):
    raga = RAGAS[raga_key]
    for seed in SEEDS:
        cycles = 3 + seed % 8
        tune = generate(raga_key, cycles=cycles, tala=tala, seed=seed, style=style)
        notes = tune.notes

        for note in notes:
            assert note.semitone % 12 in raga.pcs
            assert LOW <= note.semitone <= HIGH

        # no gaps or overlaps, and the tune fills its cycles exactly
        clock = 0.0
        for note in notes:
            assert note.start == clock
            clock += note.beats
        assert clock == cycles * TALAS[tala]

        # upward moves use the arohanam, downward moves the avarohanam
        for a, b in zip(notes, notes[1:]):
            assert raga.legal(a.semitone, b.semitone), (seed, a.swara, b.swara)
            assert abs(a.semitone - b.semitone) <= 7

        assert notes[-1].swara == "S"


def test_same_seed_gives_the_same_tune():
    first = generate("kalyani", seed=7).to_dict()
    assert generate("kalyani", seed=7).to_dict() == first
    assert generate("kalyani", seed=8).to_dict() != first


def test_a_hundred_seeds_give_a_hundred_tunes():
    tunes = {
        tuple(n.semitone for n in generate("mohanam", seed=s).notes) for s in range(100)
    }
    assert len(tunes) == 100


def test_kriti_has_three_sections_and_usually_a_refrain():
    refrains = 0
    for seed in range(40):
        tune = generate("mohanam", seed=seed)
        assert [s.name for s in tune.sections] == ["Pallavi", "Anupallavi", "Charanam"]
        kinds = Counter(p.kind for s in tune.sections for p in s.phrases)
        refrains += kinds["refrain"] > 0
    assert refrains > 30


def test_bad_choices_are_refused():
    with pytest.raises(KeyError):
        generate("nope")
    with pytest.raises(ValueError):
        generate("mohanam", tala="nope")
    with pytest.raises(ValueError):
        generate("mohanam", style="nope")
    with pytest.raises(ValueError):
        generate("mohanam", cycles=2)


@pytest.mark.parametrize("instrument", INSTRUMENTS)
def test_midi_has_every_note(instrument):
    tune = generate("mayamalavagowla", seed=3)
    midi = mido.MidiFile(file=io.BytesIO(build_midi(tune, instrument=instrument)))
    melody = midi.tracks[1]
    played = [m.note - 60 for m in melody if m.type == "note_on"]
    assert played == [n.semitone for n in tune.notes]
    bends = [m.pitch for m in melody if m.type == "pitchwheel"]
    assert not bends or bends[-1] == 0  # the pitch returns to normal


@pytest.mark.parametrize("fmt", ["wav", "mp3"])
def test_audio_has_the_right_length_and_is_not_silent(fmt):
    import soundfile

    tune = generate("mohanam", cycles=3, seed=1)
    data = render_audio(build_midi(tune, bpm=84), fmt)
    samples, rate = soundfile.read(io.BytesIO(data))
    expected = (tune.total_beats + 4) * 60 / 84 + 2
    assert abs(len(samples) / rate - expected) < 0.5
    assert abs(samples).max() > 0.1
