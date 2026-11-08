from .constants import SEMITONE, LOW, HIGH, MAX_LEAP_SEMITONES
import json
from pathlib import Path


def parse_swara(token: str) -> int:
    base = token.rstrip("',")
    if base not in SEMITONE:
        raise ValueError(f"unknown swara {token!r}")
    return SEMITONE[base] + 12 * (token.count("'") - token.count(","))


def _pc(token: str) -> int:
    """Pitch class of a swara written without octave marks."""
    if token not in SEMITONE:
        raise ValueError(f"unknown swara {token!r}")
    return SEMITONE[token] % 12


class Raga:
    def __init__(self, key: str, data: dict):
        self.key = key
        try:
            self._load(data)
        except (KeyError, ValueError) as e:
            raise ValueError(f"ragas.json: {key}: {e}") from e

    def _load(self, data: dict) -> None:
        self.name = data["display_name"]
        aro = [parse_swara(t) for t in data["arohanam"]]
        ava = [parse_swara(t) for t in data["avarohanam"]]
        if aro[0] != 0 or aro[-1] != 12 or any(b <= a for a, b in zip(aro, aro[1:])):
            raise ValueError("arohanam must rise strictly from S to S'")
        if ava[0] != 12 or ava[-1] != 0 or any(b >= a for a, b in zip(ava, ava[1:])):
            raise ValueError("avarohanam must fall strictly from S' to S")
        self.arohanam, self.avarohanam = data["arohanam"], data["avarohanam"]
        self.aro_pcs = {p % 12 for p in aro}
        self.ava_pcs = {p % 12 for p in ava}
        self.pcs = self.aro_pcs | self.ava_pcs

        self.pc_names: dict[int, str] = {}
        for t in data["arohanam"] + data["avarohanam"]:
            self.pc_names[_pc(t.rstrip("',"))] = t.rstrip("',")

        def pcs_of(field_name: str) -> list[int]:
            out = [_pc(t) for t in data.get(field_name, [])]
            for p in out:
                if p not in self.pcs:
                    raise ValueError(f"{field_name}: note outside the raga")
            return out

        vadi = pcs_of_one(data.get("vadi"), self.pcs)
        samvadi = pcs_of_one(data.get("samvadi"), self.pcs)
        nyasa = pcs_of("nyasa")
        weak = pcs_of("weak")
        self.gamaka_pcs = set(pcs_of("gamaka_notes")) or set(vadi)

        w = {pc: 1.0 for pc in self.pcs}
        for pc in weak:
            w[pc] = 0.5
        for pc in (0, 7):
            if pc in w:
                w[pc] = max(w[pc], 1.6)
        for pc in nyasa:
            w[pc] = max(w[pc], 2.0)
        for pc in samvadi:
            w[pc] = max(w[pc], 2.3)
        for pc in vadi:
            w[pc] = max(w[pc], 3.0)
        self.weight = w
        self.stable = set(nyasa) | set(vadi) | set(samvadi) | ({0} if 0 in w else set())

        self.phrases = [[_pc(t) for t in ph] for ph in data.get("phrases", [])]
        for ph in self.phrases:
            if any(p not in self.pcs for p in ph):
                raise ValueError("phrase uses a note outside the raga")

        self.ladder = [p for p in range(LOW, HIGH + 1) if p % 12 in self.pcs]
        self.index = {p: i for i, p in enumerate(self.ladder)}

    # -- rules --------------------------------------------------------------
    def legal(self, a: int, b: int) -> bool:
        """Is the move a -> b allowed by arohanam/avarohanam?"""
        if b > a:
            return b % 12 in self.aro_pcs
        if b < a:
            return b % 12 in self.ava_pcs
        return True

    def name_of(self, pitch: int) -> str:
        octave = pitch // 12
        base = self.pc_names[pitch % 12]
        return base + ("'" * octave if octave > 0 else "," * -octave)

    def place_phrase(self, pcs: list[int], anchor: float) -> list[int] | None:
        """Turn a pitch-class phrase into concrete pitches near `anchor`.

        Each note takes the octave closest to the previous note, so phrases
        keep their written shape. Returns None if it can't be played legally
        inside the range.
        """
        best, best_d = None, None
        for first in (p for p in self.ladder if p % 12 == pcs[0]):
            seq = [first]
            ok = True
            for pc in pcs[1:]:
                prev = seq[-1]
                opts = [q for q in self.ladder if q % 12 == pc]
                q = min(opts, key=lambda x: (abs(x - prev), x))
                if abs(q - prev) > MAX_LEAP_SEMITONES or not self.legal(prev, q):
                    ok = False
                    break
                seq.append(q)
            if ok and (best is None or abs(first - anchor) < best_d):
                best, best_d = seq, abs(first - anchor)
        return best


def pcs_of_one(token, valid: set[int]) -> list[int]:
    if token is None:
        return []
    pc = _pc(token)
    if pc not in valid:
        raise ValueError(f"{token}: note outside the raga")
    return [pc]


def load_ragas(path: Path | None = None) -> dict[str, Raga]:
    path = path or Path(__file__).parent / "ragas.json"
    raw = json.loads(path.read_text())
    return {k: Raga(k, v) for k, v in raw.items()}


RAGAS: dict[str, Raga] = load_ragas()  # validated at import: bad data fails at startup
