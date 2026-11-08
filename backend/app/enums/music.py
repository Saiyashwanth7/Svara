from enum import Enum
from app.music.raga import RAGAS
from app.music.styles import STYLES
from app.music.audio import AUDIO_TYPES
from app.music.constants import TALAS
from app.music.midi import INSTRUMENTS

RagaKey = Enum("RagaKey", {k: k for k in RAGAS}, type=str)
TalaName = Enum("TalaName", {k: k for k in TALAS}, type=str)
InstrumentName = Enum("InstrumentName", {k: k for k in INSTRUMENTS}, type=str)
AudioFormat = Enum("AudioFormat", {k: k for k in AUDIO_TYPES}, type=str)
StyleName = Enum("StyleName", {k: k for k in STYLES}, type=str)
