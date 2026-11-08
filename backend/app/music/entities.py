from dataclasses import dataclass, field


@dataclass
class Note:
    swara: str
    semitone: int
    beats: float
    start: float
    velocity: int
    ornament: str | None = None  # "kampita" (oscillation) or "slide" (glide in)


@dataclass
class PhraseOut:
    kind: str  # fresh | refrain | variation | sequence
    notes: list[Note]


@dataclass
class SectionOut:
    name: str
    phrases: list[PhraseOut]


@dataclass
class Composition:
    raga: str
    raga_key: str
    tala: str
    tala_beats: int
    cycles: int
    seed: int
    version: str
    style: str = "kriti"
    suggested_bpm: int = 84
    character: dict = field(default_factory=dict)
    sections: list[SectionOut] = field(default_factory=list)

    @property
    def notes(self) -> list[Note]:
        return [n for s in self.sections for p in s.phrases for n in p.notes]

    @property
    def total_beats(self) -> float:
        return self.cycles * self.tala_beats

    def to_dict(self) -> dict:
        def note(n: Note) -> dict:
            return {
                "swara": n.swara,
                "semitone": n.semitone,
                "beats": n.beats,
                "start": n.start,
                "velocity": n.velocity,
                "ornament": n.ornament,
            }

        return {
            "raga": self.raga,
            "tala": self.tala,
            "tala_beats": self.tala_beats,
            "cycles": self.cycles,
            "total_beats": self.total_beats,
            "seed": self.seed,
            "generator_version": self.version,
            "style": self.style,
            "suggested_bpm": self.suggested_bpm,
            "character": self.character,
            "sections": [
                {
                    "name": s.name,
                    "phrases": [
                        {"kind": p.kind, "notes": [note(n) for n in p.notes]}
                        for p in s.phrases
                    ],
                }
                for s in self.sections
            ],
            "notes": [note(n) for n in self.notes],
        }
