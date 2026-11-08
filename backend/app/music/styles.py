import math
import random
from dataclasses import dataclass, field
from .constants import LOW, HIGH


def _contour_kriti(skind: str, t: float) -> float:
    if skind == "pallavi":
        return 7 - 7 * t
    if skind == "anupallavi":
        return 7 + 8 * math.sin(math.pi * (t**1.2))
    return 8 * (1 - t) + 2 * math.sin(math.pi * t)


def _contour_alapana(skind: str, t: float) -> float:
    """Slow exploration that climbs in stages, then settles back to Sa."""
    if skind == "pallavi":
        return 2 + 4 * t
    if skind == "anupallavi":
        return 7 + 8 * t**0.8
    return 14 * (1 - t) ** 1.2


@dataclass(frozen=True)
class Style:
    """A whole way of playing, not just a speed. Each style changes rhythm,
    register, phrase length, leaps, how much material repeats and how heavily
    gamakas are used."""

    name: str
    description: str
    phrase_mult: int  # phrase length = half a tala x this (1 = two phrases/cycle)
    density: float  # added to the section's rhythmic density (0..1 scale)
    rhythm: str  # "cells" (beat patterns) or "long" (slow sustained notes)
    hold_p: float  # chance a phrase ends on a held note
    pakad_p: float  # chance a phrase is built around a characteristic phrase
    leap: float  # >1 = more leaps, <1 = more stepwise
    free_kinds: tuple  # weights for (fresh, variation, sequence) in open slots
    refrain: bool  # does the opening phrase return exactly?
    register: float  # semitones added to every contour target
    arch: float  # scales the rise-and-fall inside phrases
    bpm: int  # suggested tempo
    contour: str  # "kriti" | "alapana"
    kampita_min: float  # shortest note (beats) that gets an oscillation
    slide_p: float  # chance of a slide into a leap
    names: tuple  # section names
    pitch_range: tuple = (LOW, HIGH)  # soft preference for where the melody lives


STYLES: dict[str, Style] = {
    "kriti": Style(
        "kriti",
        "Structured song: pallavi, anupallavi, charanam. Balanced and tuneful.",
        1,
        0.0,
        "cells",
        0.5,
        0.7,
        1.0,
        (3, 3, 3),
        True,
        0.0,
        1.0,
        84,
        "kriti",
        1.5,
        0.3,
        ("Pallavi", "Anupallavi", "Charanam"),
    ),
    "alapana": Style(
        "alapana",
        "Slow, free exploration: long notes, heavy gamakas, climbing in stages.",
        2,
        0.0,
        "long",
        0.9,
        0.85,
        0.6,
        (6, 2, 2),
        False,
        -1.0,
        1.5,
        52,
        "alapana",
        1.0,
        0.55,
        ("Opening", "Elaboration", "Return"),
    ),
    "tillana": Style(
        "tillana",
        "Fast and rhythmic: dense short notes, driving sequences, higher register.",
        1,
        0.45,
        "cells",
        0.15,
        0.5,
        1.3,
        (2, 2, 5),
        True,
        3.0,
        1.0,
        118,
        "kriti",
        99.0,
        0.08,
        ("Pallavi", "Anupallavi", "Charanam"),
        (0, HIGH),
    ),
    "bhajan": Style(
        "bhajan",
        "Simple devotional tune: stepwise, relaxed, with a strongly repeating refrain.",
        1,
        -0.35,
        "cells",
        0.85,
        0.45,
        0.4,
        (2, 5, 3),
        True,
        -2.0,
        0.5,
        72,
        "kriti",
        1.5,
        0.2,
        ("Pallavi", "Charanam", "Pallavi (return)"),
        (-3, 12),
    ),
}
CONTOURS = {"kriti": _contour_kriti, "alapana": _contour_alapana}

# How a seed's rhythmic "feel" tilts the beat-cell choice.
FEELS = {
    "flowing": {"2": 1.6, "4": 1.4, "1": 0.8},
    "punctuated": {"3a": 2.4, "3d": 2.0, "1": 1.4, "2": 0.8},
    "lilting": {"3b": 2.4, "3c": 2.4, "2": 0.9},
}


@dataclass(frozen=True)
class Character:
    """Drawn from the seed: the personality of this particular piece."""

    register: float  # semitone shift of the whole melodic centre
    density: float  # busier or calmer than the style's norm
    pakad_p: float  # how raga-phrase-heavy
    leapiness: float
    motif_len: int  # how many notes of a phrase are reused in variations
    feel: str


def draw_character(rng: random.Random, style: Style) -> Character:
    return Character(
        register=round(rng.uniform(-2.0, 3.0), 2),
        density=round(rng.uniform(-0.15, 0.18), 2),
        pakad_p=round(max(0.2, min(0.95, style.pakad_p + rng.uniform(-0.25, 0.2))), 2),
        leapiness=round(rng.uniform(0.7, 1.45), 2),
        motif_len=rng.choice([2, 3, 4]),
        feel=rng.choice(list(FEELS)),
    )
