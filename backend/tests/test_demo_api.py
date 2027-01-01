"""The demo app: the page and the music API."""

import subprocess
import sys

import pytest
from fastapi.testclient import TestClient

from app.demo import app
from app.services import composition_services as service

client = TestClient(app)
API = "/api/v1/music"


def test_page_and_health():
    page = client.get("/")
    assert page.status_code == 200
    assert "<title>Svara" in page.text
    assert client.get("/health").json() == {"status": "ok"}


def test_options_list_everything_the_page_needs():
    options = client.get(f"{API}/options").json()
    assert {r["key"] for r in options["ragas"]} >= {"mohanam", "kalyani"}
    assert {s["key"] for s in options["styles"]} >= {"kriti", "alapana"}
    assert "flute" in options["instruments"]


def test_tune_can_be_repeated_with_its_seed():
    first = client.get(f"{API}/tune", params={"raga": "kalyani"}).json()
    again = client.get(
        f"{API}/tune", params={"raga": "kalyani", "seed": first["seed"]}
    ).json()
    assert again == first


def test_audio_is_an_mp3_and_reports_its_seed():
    res = client.get(f"{API}/audio", params={"raga": "mohanam", "cycles": 3, "seed": 5})
    assert res.status_code == 200
    assert res.headers["content-type"] == "audio/mpeg"
    assert res.headers["x-seed"] == "5"
    assert len(res.content) > 10_000


@pytest.mark.parametrize(
    "bad",
    [
        {},
        {"raga": "nope"},
        {"raga": "mohanam", "cycles": 2},
        {"raga": "mohanam", "cycles": 33},
        {"raga": "mohanam", "instrument": "drums"},
    ],
)
def test_bad_choices_are_refused(bad):
    assert client.get(f"{API}/audio", params=bad).status_code == 422


def test_very_long_tunes_are_refused():
    res = client.get(
        f"{API}/audio", params={"raga": "mohanam", "cycles": 32, "bpm": 40}
    )
    assert res.status_code == 422
    assert "too long" in res.json()["detail"]


def test_busy_server_says_so_and_recovers(monkeypatch):
    monkeypatch.setattr(service, "RENDER_WAIT_SECONDS", 0.01)
    params = {"raga": "mohanam", "cycles": 3}
    for _ in range(service.MAX_RENDERS):
        service._render_slots.acquire()
    try:
        assert client.get(f"{API}/audio", params=params).status_code == 503
    finally:
        for _ in range(service.MAX_RENDERS):
            service._render_slots.release()
    assert client.get(f"{API}/audio", params=params).status_code == 200


def test_demo_does_not_load_the_database_or_settings():
    code = (
        "import sys, app.demo;"
        "assert not {'sqlalchemy', 'redis', 'app.core.config'} & set(sys.modules)"
    )
    subprocess.run([sys.executable, "-c", code], check=True)


def test_page_files_are_served():
    for name in ("style.css", "app.js", "art.svg", "toran.svg", "muggu.svg", "logo.svg", "fonts/ntr-latin.woff2"):
        assert client.get(f"/static/{name}").status_code == 200, name
