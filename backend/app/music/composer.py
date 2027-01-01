import random
import math
from .styles import FEELS, Style, draw_character, CONTOURS
from .constants import BEAT_CELLS, MAX_LEAP, MAX_LEAP_SEMITONES, STEP_W
from .raga import Raga
from dataclasses import dataclass, field
from collections import deque

from .rhythm import make_rhythm, make_rhythm_long


@dataclass
class _Phrase:
    pitches: list[int]
    rhythm: list[float]
    kind: str


# --------------------------------------------------------------------------
# Composer
# --------------------------------------------------------------------------
class Composer:
    def __init__(
        self,
        raga: Raga,
        rng: random.Random,
        tala_beats: int,
        temperature: float,
        style: Style,
    ):
        self.raga = raga
        self.rng = rng
        self.tb = tala_beats
        self.style = style
        self.char = draw_character(rng, style)  # this seed's personality
        self.pb = tala_beats // 2 * style.phrase_mult  # beats per phrase
        self.temp = max(0.2, temperature)
        self.recent_pakads: deque[int] = deque(maxlen=4)

    # -- helpers ------------------------------------------------------------
    def _rhythm(self, density: float, hold: bool) -> list[float]:
        if self.style.rhythm == "long":
            return make_rhythm_long(self.rng, self.pb, hold)
        return make_rhythm(self.rng, self.pb, density, hold, self.char.feel)

    def _fits(self, ps: list[int]) -> bool:
        return all(p in self.raga.index for p in ps)

    def _boundary_ok(self, start: int, first: int) -> bool:
        return abs(first - start) <= MAX_LEAP_SEMITONES and self.raga.legal(
            start, first
        )

    def _shift_into_boundary(
        self, ps: list[int], start: int, bias: int = 0
    ) -> list[int] | None:
        """Octave-shift a phrase head so it joins `start` smoothly.
        bias > 0 prefers the higher octave (rising development), < 0 the lower."""
        if bias:
            order = sorted((0, 12, -12), key=lambda s: -s * bias)
        else:
            order = sorted((0, 12, -12), key=lambda s: abs(ps[0] + s - start))
        for sh in order:
            q = [p + sh for p in ps]
            if self._fits(q) and self._boundary_ok(start, q[0]):
                return q
        return None

    def pick_target(self, desired: float, avoid: int | None = None) -> int:
        cands = [
            p for p in self.raga.ladder if p % 12 in self.raga.stable and p != avoid
        ]
        ws = [math.exp(-(((p - desired) / 2.5) ** 2)) + 1e-3 for p in cands]
        return self.rng.choices(cands, weights=ws)[0]

    def _reachable_target(self, target: int, from_pitch: int, moves: int) -> int:
        """Keep the planned resting note if it can be reached comfortably,
        otherwise take the closest stable note that can."""
        r = self.raga
        reach = max(1, moves) * 2
        fi = r.index[from_pitch]
        if abs(r.index[target] - fi) <= reach:
            return target
        cands = [
            p
            for p in r.ladder
            if p % 12 in r.stable
            and abs(r.index[p] - fi) <= reach
            and abs(p - from_pitch) <= moves * 5
        ]
        if not cands:
            return min(
                r.ladder,
                key=lambda p: abs(p - from_pitch) + (0 if p % 12 in r.stable else 3),
            )
        return min(cands, key=lambda p: abs(p - target))

    def _cadence_neighbor(self, start: int, moves: int) -> int | None:
        r = self.raga
        i0 = r.index[0]
        opts = []
        if i0 + 1 < len(r.ladder) and r.legal(r.ladder[i0 + 1], 0):
            opts.append((r.ladder[i0 + 1], 3))  # approach from above (usual)
        if i0 - 1 >= 0 and r.legal(r.ladder[i0 - 1], 0):
            opts.append((r.ladder[i0 - 1], 1))
        opts = [
            (p, w)
            for p, w in opts
            if abs(p - start) <= moves * MAX_LEAP_SEMITONES
            and abs(r.index[p] - r.index[start]) <= moves * 2
        ]
        if not opts:
            return None
        return self.rng.choices([o[0] for o in opts], weights=[o[1] for o in opts])[0]

    # -- the guided walk ----------------------------------------------------
    def _choose(self, prev, T, i, k, li, lp, onset, arch, hist) -> int:
        r, L, idx, rng = self.raga, self.raga.ladder, self.raga.index, self.rng
        ci, Ti = idx[prev], idx[T]
        left = k - i  # moves still needed to reach the next fixed note
        span = k - li
        frac = (i - li) / span
        ideal = lp + (T - lp) * frac
        if span >= 4:
            ideal += arch * math.sin(math.pi * frac)
        strong = onset % 1 == 0
        d_prev = idx[hist[-1]] - idx[hist[-2]] if len(hist) >= 2 else 0

        cands: list[int] = []
        ws: list[float] = []
        fallback: list[tuple[int, int]] = []
        for ni in range(max(0, ci - MAX_LEAP), min(len(L) - 1, ci + MAX_LEAP) + 1):
            q = L[ni]
            if not r.legal(prev, q) or abs(q - prev) > MAX_LEAP_SEMITONES:
                continue
            if left == 1 and not r.legal(q, T):
                continue
            fallback.append((abs(ni - Ti), q))
            if abs(ni - Ti) > left * MAX_LEAP or abs(q - T) > left * MAX_LEAP_SEMITONES:
                continue
            d = ni - ci
            w = STEP_W[abs(d)] * r.weight[q % 12]
            if not (self.style.pitch_range[0] <= q <= self.style.pitch_range[1]):
                w *= 0.12  # stay in this style's natural register
            if abs(d) >= 2:
                w *= self.style.leap * self.char.leapiness
            if strong and q % 12 in r.stable:
                w *= 1.7
            w *= (
                math.exp(-(((q - ideal) / (3.5 * (0.6 + 0.4 * self.temp))) ** 2)) + 0.02
            )
            if d != 0 and d_prev != 0:
                same = (d > 0) == (d_prev > 0)
                if abs(d_prev) >= 2:  # a leap is answered by a step back
                    w *= 0.5 if same else 1.6
                else:
                    w *= 1.25 if same else 0.9
            if len(hist) >= 2 and q == hist[-1] == hist[-2]:
                w *= 1e-4
            if left == 1 and q == T and d == 0:
                w *= 0.1  # don't arrive on the resting note by repeating it
            if len(hist) >= 3 and q == hist[-2] and hist[-1] == hist[-3]:
                w *= 0.35  # no endless A-B-A-B
            cands.append(q)
            ws.append(max(w, 1e-6) ** (1.0 / self.temp))
        if not cands:
            return min(fallback)[1] if fallback else prev
        return rng.choices(cands, weights=ws)[0]

    def _walk(self, rhythm, start, target, history, prefix=(), extra=None, arch=0.0):
        n = len(rhythm)
        onsets, acc = [], 0.0
        for d in rhythm:
            onsets.append(acc)
            acc += d
        fixed = {i: p for i, p in enumerate(prefix[: n - 1])}
        if extra:
            fixed.update(extra)
        fixed[n - 1] = target
        hist = list(history)[-3:]
        if not hist or hist[-1] != start:
            hist.append(start)
        out, prev, li, lp = [], start, -1, start
        for i in range(n):
            if i in fixed:
                p = fixed[i]
                li, lp = i, p
            else:
                k = min(j for j in fixed if j > i)
                p = self._choose(prev, fixed[k], i, k, li, lp, onsets[i], arch, hist)
            out.append(p)
            hist.append(p)
            prev = p
        return out

    # -- characteristic phrases (pakads) --------------------------------------
    def _pakad_option(self, onsets, n, start, target, max_end):
        r = self.raga
        if not r.phrases:
            return None
        for _ in range(6):
            weights = [
                1.0 / (1 + 3 * self.recent_pakads.count(i))
                for i in range(len(r.phrases))
            ]
            pid = self.rng.choices(range(len(r.phrases)), weights=weights)[0]
            pk = r.phrases[pid]
            m_max = min(len(pk), max_end)
            if m_max < 3:
                continue
            m = self.rng.randint(3, m_max)
            s = self.rng.randint(0, len(pk) - m)
            pcs = pk[s : s + m]
            options = []
            for j in range(0, max_end - m + 1):
                if onsets[j] % 1 != 0:
                    continue
                seq = r.place_phrase(pcs, start + (target - start) * (j / n))
                if seq is None or (j == 0 and not self._boundary_ok(start, seq[0])):
                    continue
                r_ = self.raga.index
                if abs(r_[seq[0]] - r_[start]) > (j + 1) * 2:
                    continue
                if abs(r_[seq[-1]] - r_[target]) > (n - (j + m)) * 2:
                    continue
                options.append((j, seq))
            if options:
                self.recent_pakads.append(pid)
                return self.rng.choice(options)
        return None

    # -- building one phrase ------------------------------------------------
    def _head_prefix(self, ref: _Phrase, start: int):
        k = min(self.char.motif_len, len(ref.rhythm) - 2)
        if k < 1:
            return None
        return self._shift_into_boundary(ref.pitches[:k], start)

    def _sequence_prefix(self, ref: _Phrase, start: int, bias: int):
        r = self.raga
        base = ref.pitches[: len(ref.rhythm) - 2]
        if len(base) < 3:
            return None
        shifts = sorted(
            (1, 2, 3, -1, -2, -3), key=lambda d: (-(d * bias > 0), self.rng.random())
        )
        for d in shifts:
            ids = [r.index[p] + d for p in base]
            if min(ids) < 0 or max(ids) >= len(r.ladder):
                continue
            ps = [r.ladder[i] for i in ids]
            if not all(
                r.legal(a, b) and abs(a - b) <= MAX_LEAP_SEMITONES
                for a, b in zip(ps, ps[1:])
            ):
                continue
            ps = self._shift_into_boundary(ps, start, bias)
            if ps:
                return ps
        return None

    @staticmethod
    def _has_run(seq: list[int], limit: int = 3) -> bool:
        run = 1
        for a, b in zip(seq, seq[1:]):
            run = run + 1 if a == b else 1
            if run > limit:
                return True
        return False

    def _make_phrase(
        self,
        kind,
        ref,
        start,
        history,
        target,
        density,
        hold,
        arch,
        pakad_p,
        cadence,
        bias,
    ) -> _Phrase:
        ph = self._make_phrase_inner(
            kind,
            ref,
            start,
            history,
            target,
            density,
            hold,
            arch,
            pakad_p,
            cadence,
            bias,
        )
        tries = 0
        while not self._phrase_ok(start, history, ph.pitches) and tries < 14:
            tries += 1  # stuck, illegal or leaping: start over with fresh material
            ph = self._make_phrase_inner(
                "fresh",
                None,
                start,
                history,
                target,
                density,
                hold,
                arch,
                pakad_p if tries < 7 else 0.0,
                cadence,
                bias,
            )
        return ph

    def _phrase_ok(self, start: int, history, pitches: list[int]) -> bool:
        seq = [start] + pitches
        if any(
            abs(a - b) > MAX_LEAP_SEMITONES or not self.raga.legal(a, b)
            for a, b in zip(seq, seq[1:])
        ):
            return False
        return not self._has_run(list(history)[-3:] + pitches)

    def _make_phrase_inner(
        self,
        kind,
        ref,
        start,
        history,
        target,
        density,
        hold,
        arch,
        pakad_p,
        cadence,
        bias,
    ) -> _Phrase:
        if kind == "refrain" and ref:
            for sh in (0, 12, -12):
                ps = [p + sh for p in ref.pitches]
                if self._fits(ps) and self._boundary_ok(start, ps[0]):
                    return _Phrase(ps, list(ref.rhythm), "refrain")
            kind = "variation"

        prefix, rhythm = None, None
        if kind == "sequence" and ref:
            prefix = self._sequence_prefix(ref, start, bias)
            if prefix is None:
                kind = "variation"
        if kind == "variation" and ref:
            if prefix is None:
                prefix = self._head_prefix(ref, start)
            if prefix is None:
                kind = "fresh"
        if kind in ("variation", "sequence") and ref:
            rhythm = list(ref.rhythm)
        else:
            kind, prefix = "fresh", None
            rhythm = self._rhythm(density, hold)
            for attempt in range(
                30
            ):  # a cadence needs room to approach Sa from a neighbour
                if not cadence or (
                    len(rhythm) >= 3
                    and self._cadence_neighbor(start, len(rhythm) - 1) is not None
                ):
                    break
                rhythm = self._rhythm(min(1.0, density + 0.04 * attempt), True)

        n = len(rhythm)
        if not cadence:
            target = self._reachable_target(
                target, prefix[-1] if prefix else start, n - len(prefix or ())
            )
        onsets, acc = [], 0.0
        for d in rhythm:
            onsets.append(acc)
            acc += d

        extra: dict[int, int] = {}
        if cadence and n >= 3:
            nb = self._cadence_neighbor(start, n - 1)
            if nb is not None:
                extra[n - 2] = nb
        if kind == "fresh" and self.rng.random() < pakad_p:
            max_end = n - 2 - (1 if extra else 0)
            opt = self._pakad_option(onsets, n, start, target, max_end)
            if opt:
                j, seq = opt
                extra.update({j + q: p for q, p in enumerate(seq)})

        pitches = self._walk(rhythm, start, target, history, prefix or (), extra, arch)
        for _ in range(8):
            if not ref or kind == "fresh" or pitches != ref.pitches:
                break
            pitches = self._walk(
                rhythm, start, target, history, prefix or (), extra, arch
            )
        return _Phrase(pitches, rhythm, kind)

    # -- form ---------------------------------------------------------------
    @staticmethod
    def _split_cycles(c: int) -> tuple[int, int, int]:
        p = max(1, round(c * 0.3))
        a = max(1, round(c * 0.4))
        ch = c - p - a
        if ch < 1:
            ch, a = 1, c - p - 1
        return p, a, ch

    def _contour(self, skind: str, t: float, k: int, last: bool) -> float:
        d = CONTOURS[self.style.contour](skind, t)
        d += self.style.register + self.char.register
        if k % 2 == 0 and not last:  # question phrases rest a little higher
            d += 1.5
        return max(-3.0, min(15.0, d))

    def _choose_kind(self, skind, k, m, t, local, allp):
        rng = self.rng
        M = allp[0] if allp else None
        if skind == "pallavi":
            if k == 0:
                return "fresh", None
            if k == 1:
                return "variation", M
            if k == 2 and m >= 4:
                return "refrain", M
            if k == 3:
                return "variation", local[1]
            return rng.choices(
                ["fresh", "variation", "sequence"], self.style.free_kinds
            )[0], rng.choice(local)
        if skind == "anupallavi":
            if k == 0:
                return "sequence", M
            if 0.4 <= t <= 0.7:
                return "fresh", None  # climax: new material
            f, v, q = self.style.free_kinds
            return (
                rng.choices(["fresh", "sequence", "variation"], [f, q + 1, v])[0],
                local[-1],
            )
        if k == 0:
            return "refrain", M  # the pallavi returns
        if k == 1:
            return "variation", (allp[1] if len(allp) > 1 else M)
        return (
            rng.choices(["fresh", "variation", "sequence"], self.style.free_kinds)[0],
            local[-1],
        )

    def compose(self, cycles: int) -> list[tuple[str, list[tuple[_Phrase, int]]]]:
        p_c, a_c, c_c = self._split_cycles(cycles)
        nm = self.style.names
        plan = [
            (nm[0], "pallavi", p_c),
            (nm[1], "anupallavi", a_c),
            (nm[2], "charanam", c_c),
        ]
        sections = []
        allp: list[_Phrase] = []
        history: list[int] = [0]
        start, prev_target = 0, None

        for si, (name, skind, cyc) in enumerate(plan):
            m = max(1, 2 * cyc // self.style.phrase_mult)
            local: list[_Phrase] = []
            out: list[tuple[_Phrase, int]] = []
            for k in range(m):
                t = k / (m - 1) if m > 1 else 1.0
                last = k == m - 1
                final = last and si == len(plan) - 1
                kind, ref = self._choose_kind(skind, k, m, t, local, allp)
                if kind == "refrain" and not self.style.refrain:
                    kind = "variation"
                if final:
                    kind = "fresh"

                if final or (last and skind == "pallavi"):
                    target = 0
                else:
                    target = self.pick_target(
                        self._contour(skind, t, k, last), prev_target
                    )

                bump = math.sin(math.pi * t)
                if skind == "pallavi":
                    density = 0.30 + 0.10 * t
                elif skind == "anupallavi":
                    density = 0.35 + 0.40 * bump
                else:
                    density = 0.45 - 0.25 * t
                density = max(
                    0.0, min(1.0, density + self.style.density + self.char.density)
                )
                climax = skind == "anupallavi" and 0.4 <= t <= 0.7
                arch = (
                    4.0 if climax else (2.0 if k % 2 == 0 else 0.5)
                ) * self.style.arch
                hold = last or self.rng.random() < self.style.hold_p * (
                    1.2 if k % 2 == 0 else 0.7
                )

                ph = self._make_phrase(
                    kind,
                    ref,
                    start,
                    history,
                    target,
                    density,
                    hold,
                    arch,
                    pakad_p=self.char.pakad_p,
                    cadence=final,
                    bias=+1 if skind == "anupallavi" else 0,
                )
                local.append(ph)
                allp.append(ph)
                out.append((ph, k))
                history = (history + ph.pitches)[-3:]
                start = ph.pitches[-1]
                prev_target = ph.pitches[-1]
            sections.append((name, skind, out))
        return sections
