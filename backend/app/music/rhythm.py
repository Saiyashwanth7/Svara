import random
from .styles import FEELS
from .constants import BEAT_CELLS


def make_rhythm(
    rng: random.Random, beats: int, density: float, hold: bool, feel: str = "flowing"
) -> list[float]:
    """Fill `beats` beats with note durations. density 0..1 = sparse..busy."""
    d = max(0.0, min(1.0, density))
    base = {
        "1": 3.0 * (1 - d) + 0.4,
        "2": 2.2,
        "3a": 0.4 + d,
        "3b": 0.4 + d,
        "3c": 0.3 + d,
        "3d": 0.3 + 0.5 * d,
        "4": 0.05 + 2.4 * d * d,
    }
    for key, mult in FEELS[feel].items():
        base[key] *= mult
    out: list[float] = []
    prev = None
    b = 0
    while b < beats:
        remaining = beats - b
        if hold and remaining == 2 and beats >= 3 and rng.random() < 0.65:
            out.append(2.0)  # long held note to close the phrase
            break
        if hold and remaining == 1:
            key = "1"
        else:
            ws = dict(base)
            if prev == "4":
                ws["4"] *= 0.4
            key = rng.choices(list(ws), weights=list(ws.values()))[0]
        out.extend(BEAT_CELLS[key])
        prev = key
        b += 1
    return out


def make_rhythm_long(rng: random.Random, beats: int, hold: bool) -> list[float]:
    """Slow, sustained notes for alapana-style playing."""
    options = [(0.5, 1), (1.0, 3), (1.5, 2), (2.0, 3), (3.0, 1)]
    final = (2.0 if beats >= 4 else 1.0) if hold else 0.0
    out: list[float] = []
    rem = beats - final
    while rem > 0:
        opts = [(d, w) for d, w in options if d <= rem]
        out.append(rng.choices([o[0] for o in opts], weights=[o[1] for o in opts])[0])
        rem -= out[-1]
    if final:
        out.append(final)
    return out
