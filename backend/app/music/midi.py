from __future__ import annotations
from .entities import Composition
import io
import math

import mido

TPB = 480  # ticks per beat
BEND_RANGE = 2  # semitones: the General MIDI default, so no RPN setup is needed

# name -> General MIDI program number (0-based)
INSTRUMENTS = {
    "flute": 73,
    "violin": 40,
    "sitar": 104,
    "shehnai": 111,
    "oboe": 68,
    "clarinet": 71,
    "saxophone": 65,
    "cello": 42,
    "trumpet": 56,
    "guitar": 24,
    "nylon_guitar": 24,
    "steel_guitar": 25,
    "harp": 46,
    "piano": 0,
    "marimba": 12,
}
# Plucked/struck instruments can't bend a note, so gamakas are skipped for them.
NO_BEND = {"piano", "harp", "marimba"}


def _bend(semitones: float) -> int:
    return max(-8192, min(8191, int(8191 * semitones / BEND_RANGE)))


def build_midi(
    comp: Composition,
    sa: int = 60,
    bpm: int = 84,
    instrument: str = "flute",
    drone: bool = True,
    gamaka: bool = True,
) -> bytes:
    if instrument not in INSTRUMENTS:
        raise ValueError(
            f"unknown instrument {instrument!r}; choose from {list(INSTRUMENTS)}"
        )

    mid = mido.MidiFile(type=1, ticks_per_beat=TPB)

    meta = mido.MidiTrack()
    meta.append(
        mido.MetaMessage("track_name", name=f"{comp.raga} ({comp.tala})", time=0)
    )
    meta.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(bpm), time=0))
    meta.append(
        mido.MetaMessage(
            "time_signature", numerator=comp.tala_beats, denominator=4, time=0
        )
    )
    mid.tracks.append(meta)

    # ---- melody -------------------------------------------------------------
    events: list[tuple[int, int, int, mido.Message]] = []  # (tick, order, seq, msg)
    seq = 0

    def add(tick: int, order: int, msg: mido.Message) -> None:
        nonlocal seq
        events.append((tick, order, seq, msg))
        seq += 1

    # order: 0 note_off, 1 bend reset / slide start, 2 note_on, 3 bends after onset
    add(
        0, 0, mido.Message("program_change", program=INSTRUMENTS[instrument], channel=0)
    )

    prev_semitone = None
    for n in comp.notes:
        pitch = max(0, min(127, sa + n.semitone))
        on = round(n.start * TPB)
        dur = round(n.beats * TPB)
        off = on + dur - min(12, dur // 8)  # tiny gap so repeated notes articulate
        orn = n.ornament if gamaka and instrument not in NO_BEND else None

        if orn == "slide" and prev_semitone is not None:
            interval = max(
                -BEND_RANGE, min(BEND_RANGE, n.semitone - prev_semitone)
            )  # a scoop into the note
            slide_ticks = min(TPB // 3, dur // 2)
            add(on, 1, mido.Message("pitchwheel", pitch=_bend(-interval), channel=0))
            steps = 6
            for s in range(1, steps + 1):
                frac = s / steps
                eased = 1 - (1 - frac) ** 2
                add(
                    on + int(slide_ticks * frac),
                    3,
                    mido.Message(
                        "pitchwheel", pitch=_bend(-interval * (1 - eased)), channel=0
                    ),
                )
        add(on, 2, mido.Message("note_on", note=pitch, velocity=n.velocity, channel=0))

        if orn == "kampita":
            step = TPB // 24
            begin = on + TPB // 3
            period = TPB / 3
            for tick in range(begin, off, step):
                ramp = min(1.0, (tick - begin) / (TPB / 2))
                semis = 0.4 * ramp * math.sin(2 * math.pi * (tick - begin) / period)
                add(tick, 3, mido.Message("pitchwheel", pitch=_bend(semis), channel=0))

        add(off, 0, mido.Message("note_off", note=pitch, velocity=0, channel=0))
        if orn:
            add(off, 1, mido.Message("pitchwheel", pitch=0, channel=0))
        prev_semitone = n.semitone

    track = mido.MidiTrack()
    last = 0
    for tick, _, _, msg in sorted(events, key=lambda e: e[:3]):
        track.append(msg.copy(time=tick - last))
        last = tick
    mid.tracks.append(track)

    # ---- drone --------------------------------------------------------------
    if drone:
        total = round((comp.total_beats + 4) * TPB)
        d = mido.MidiTrack()
        d.append(mido.Message("program_change", program=89, channel=1, time=0))
        pitches = [sa - 12, sa - 5, sa]
        vels = [46, 40, 34]
        for p, v in zip(pitches, vels):
            d.append(mido.Message("note_on", note=p, velocity=v, channel=1, time=0))
        for i, p in enumerate(pitches):
            d.append(
                mido.Message(
                    "note_off",
                    note=p,
                    velocity=0,
                    channel=1,
                    time=total if i == 0 else 0,
                )
            )
        mid.tracks.append(d)

    buf = io.BytesIO()
    mid.save(file=buf)
    return buf.getvalue()
