from typing import Annotated

from fastapi import APIRouter, Query, Response

from app.music.audio import AUDIO_TYPES
from app.music.constants import TALAS
from app.music.midi import INSTRUMENTS
from app.music.raga import RAGAS
from app.music.styles import STYLES
from app.schema.music import CompositionParams, TuneParams
from app.services.composition_services import compose_tune, render_tune

router = APIRouter()

# These are plain `def` functions on purpose: making audio keeps the CPU busy,
# and FastAPI runs `def` routes in a thread so other requests are not blocked.


@router.get("/options")
def get_options():
    """Ragas, styles, talas and instruments to choose from."""
    return {
        "ragas": [
            {
                "key": key,
                "name": raga.name,
                "arohanam": raga.arohanam,
                "avarohanam": raga.avarohanam,
            }
            for key, raga in RAGAS.items()
        ],
        "styles": [
            {"key": key, "description": style.description, "bpm": style.bpm}
            for key, style in STYLES.items()
        ],
        "talas": [{"key": key, "beats": beats} for key, beats in TALAS.items()],
        "instruments": list(INSTRUMENTS),
    }


@router.get("/tune")
def get_tune(params: Annotated[CompositionParams, Query()]):
    """The notes of a tune. Send its `seed` again to get the same tune back."""
    return compose_tune(params).to_dict()


@router.get(
    "/audio",
    response_class=Response,
    responses={200: {"content": {kind: {} for kind in AUDIO_TYPES.values()}}},
)
def get_audio(params: Annotated[TuneParams, Query()]):
    """The same tune as an mp3 or wav file."""
    tune, data = render_tune(params)
    filename = f"{tune.raga_key}-{tune.style}-{tune.seed}.{params.format.value}"
    return Response(
        data,
        media_type=AUDIO_TYPES[params.format.value],
        headers={
            "Content-Disposition": f'inline; filename="{filename}"',
            "X-Seed": str(tune.seed),
        },
    )
