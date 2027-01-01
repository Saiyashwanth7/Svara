"""The public demo: the music API and one web page.

It needs no login, database, Redis or .env file.
Run it from the backend folder: uvicorn app.demo:app --reload
"""

from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.exceptions.handlers import register_exception_handler
from app.routers.v1 import music

PAGE = Path(__file__).parent / "demo_page"

app = FastAPI(title="Svara demo", version="1.0.0")
register_exception_handler(app)
app.include_router(music.router, prefix="/api/v1/music", tags=["music"])
app.mount("/static", StaticFiles(directory=PAGE), name="static")


@app.get("/", include_in_schema=False)
def page():
    return FileResponse(PAGE / "index.html")


@app.api_route("/health", methods=["GET", "HEAD"], include_in_schema=False)
def health():
    return {"status": "ok"}
