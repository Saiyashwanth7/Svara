# pyright: reportInvalidTypeForm=false

from pydantic import BaseModel, Field

from app.enums.music import (
    AudioFormat,
    InstrumentName,
    RagaKey,
    StyleName,
    TalaName,
)


class CompositionParams(BaseModel):
    raga: RagaKey
    style: StyleName = StyleName.kriti
    tala: TalaName = TalaName.adi
    cycles: int = Field(
        8, ge=3, le=32, description="tala cycles (avartanams) to compose"
    )
    seed: int | None = Field(
        None, description="repeat a piece you liked; leave empty for a new one"
    )
    temperature: float = Field(
        1.0, ge=0.3, le=2.0, description="low = conservative, high = adventurous"
    )


class RenderParams(BaseModel):
    instrument: InstrumentName = InstrumentName.flute
    format: AudioFormat = AudioFormat.mp3
    bpm: int | None = Field(
        None, ge=40, le=200, description="leave empty to use the style's own tempo"
    )
    sa: int = Field(60, ge=36, le=72, description="MIDI note for Sa, 60 = C4")
    drone: bool = True
    gamaka: bool = True


class TuneParams(CompositionParams, RenderParams):
    """Everything needed to compose a tune and play it."""
