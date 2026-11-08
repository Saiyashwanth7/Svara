from .composer import Composer
from .entities import Composition, Note, PhraseOut, SectionOut
import math
from .styles import STYLES
from .raga import RAGAS
from .constants import TALAS, GENERATOR_VERSION
import random


def generate(
    raga_key: str,
    cycles: int = 8,
    tala: str = "adi",
    seed: int | None = None,
    temperature: float = 1.0,
    style: str = "kriti",
) -> Composition:
    """Compose a piece. Raises KeyError (raga) or ValueError (tala/cycles/style)."""
    raga = RAGAS[raga_key]
    if style not in STYLES:
        raise ValueError(f"unknown style {style!r}; choose from {list(STYLES)}")
    st = STYLES[style]
    if tala not in TALAS:
        raise ValueError(f"unknown tala {tala!r}; choose from {list(TALAS)}")
    if cycles < 3:
        raise ValueError("cycles must be at least 3 (one per section)")
    if seed is None:
        seed = random.SystemRandom().randrange(2**32)
    rng = random.Random(seed)
    tb = TALAS[tala]
    comp = Composer(raga, rng, tb, temperature, st)
    plan = comp.compose(cycles)

    result = Composition(
        raga.name,
        raga_key,
        tala,
        tb,
        cycles,
        seed,
        GENERATOR_VERSION,
        style=style,
        suggested_bpm=st.bpm,
        character=dict(vars(comp.char)),
    )
    clock = 0.0
    prev_pitch = None
    for name, skind, phrases in plan:
        n_ph = len(phrases)
        sec = SectionOut(name, [])
        for ph, k in phrases:
            t = k / (n_ph - 1) if n_ph > 1 else 1.0
            if skind == "pallavi":
                base = 74
            elif skind == "anupallavi":
                base = 78 + int(10 * math.sin(math.pi * t))
            else:
                base = 76 - int(6 * t)
            notes: list[Note] = []
            for i, (p, d) in enumerate(zip(ph.pitches, ph.rhythm)):
                v = base + rng.randint(-3, 3)
                if clock % tb == 0:
                    v += 12
                elif clock % 1 == 0:
                    v += 5
                if i == len(ph.pitches) - 1:
                    v -= 4
                orn = None
                if d >= st.kampita_min and p % 12 in raga.gamaka_pcs:
                    orn = "kampita"
                elif (
                    prev_pitch is not None
                    and 3 <= abs(p - prev_pitch) <= 7
                    and d >= 1
                    and rng.random() < st.slide_p
                ):
                    orn = "slide"
                notes.append(
                    Note(raga.name_of(p), p, d, clock, max(1, min(127, v)), orn)
                )
                clock += d
                prev_pitch = p
            sec.phrases.append(PhraseOut(ph.kind, notes))
        result.sections.append(sec)
    return result
