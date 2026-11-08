GENERATOR_VERSION = "3.0.0"

# Swara name -> semitones above Sa. Octave is written with ' (upper) or , (lower).
SEMITONE = {
    "S": 0,
    "R1": 1,
    "R2": 2,
    "R3": 3,
    "G1": 2,
    "G2": 3,
    "G3": 4,
    "M1": 5,
    "M2": 6,
    "P": 7,
    "D1": 8,
    "D2": 9,
    "D3": 10,
    "N1": 9,
    "N2": 10,
    "N3": 11,
}

TALAS = {"adi": 8, "rupakam": 6}  # beats per cycle (must be even: 2 phrases per cycle)
LOW, HIGH = -5, 16  # playable range: mandra Pa .. tara Ga
MAX_LEAP = 3  # in scale steps
MAX_LEAP_SEMITONES = 7
STEP_W = {0: 0.22, 1: 1.0, 2: 0.6, 3: 0.18}  # preference for step sizes

# One beat is filled by one of these cells (durations in beats).
BEAT_CELLS = {
    "1": [1.0],
    "2": [0.5, 0.5],
    "3a": [0.75, 0.25],
    "3b": [0.5, 0.25, 0.25],
    "3c": [0.25, 0.25, 0.5],
    "3d": [0.25, 0.75],
    "4": [0.25, 0.25, 0.25, 0.25],
}
