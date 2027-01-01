# Svara

Svara composes new tunes that follow the rules of a Carnatic raga, and plays them.

**Live demo:** https://svara-dgmd.onrender.com (free server, so the first visit can take about a minute)

It uses written rules and weighted random choices. It is not a trained AI model.

- **5 ragas:** Mohanam, Hamsadhwani, Shankarabharanam, Kalyani, Mayamalavagowla
- **4 styles:** kriti, alapana, tillana, bhajan
- **Output:** notes as JSON, or audio as mp3 or wav

## Run the demo

The demo needs no login, database or `.env` file. From the `backend` folder, with Python 3.12:

```
pip install -r requirements-demo.txt
pip install --no-deps tinysoundfont==0.3.7
uvicorn app.demo:app --reload
```

Open http://127.0.0.1:8000, pick a raga and press **Compose**. API docs are at `/docs`.

`tinysoundfont` is installed with `--no-deps` because it asks for PyAudio, which is only needed to play through speakers and is hard to install on servers.

## How a tune is made

1. **Form:** the tune is split into three sections, for example pallavi, anupallavi and charanam.
2. **Phrases:** each phrase moves towards a resting note of the raga.
3. **Repetition:** the opening phrase can return, change its ending, or move up or down the scale.
4. **Raga rules:** upward moves use only arohanam notes, and downward moves use only avarohanam notes. Typical phrases of the raga are mixed in.
5. **Sound:** the notes become MIDI, with gamakas as pitch bends and a drone. A SoundFont turns that into audio.

Every tune has a seed number. The same seed and choices always give the same tune.

## API

| Address | What it returns |
|---|---|
| `/api/v1/music/options` | Ragas, styles, talas and instruments |
| `/api/v1/music/tune?raga=kalyani&seed=7` | The notes |
| `/api/v1/music/audio?raga=kalyani&seed=7&instrument=violin` | The same tune as audio |

Audio is limited to 120 seconds per tune and 2 tunes being made at once, so a small server does not run out of memory.

## Tests

```
pip install pytest==9.0.1 httpx==0.28.1
python -m pytest
```

They check 800 tunes across every raga, tala and style: only notes of the raga, legal moves up and down, exact length, and an ending on Sa. GitHub Actions runs them on every push.

## Limits

- The tests check the rules, not whether a tune sounds good. No musician has reviewed it yet.
- Gamakas are simple: a small oscillation on long notes and short slides. Real gamakas are much richer and differ for each raga.
- The raga rules are simplified to scales, important notes and short phrases.

## Status

The music engine and demo work. Accounts and saved tunes (`app/main.py`) are unfinished and are not part of the demo.

## AI use

The demo page and its drawings, music API, tests and this README were written with Claude in January 2027.
