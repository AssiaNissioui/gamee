"""
One-off helper that generates a small looping 8-bit style background track
and saves it as assets/music.wav, so the game has music without needing any
external audio file. Uses only the standard library (math + wave).

You normally don't need to re-run this — assets/music.wav is already
generated. Kept here in case you want to tweak the tune.
"""
import math
import os
import struct
import wave

SAMPLE_RATE = 44100
OUT_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                         "assets", "music.wav")

# Simple upbeat arpeggio loop (note, duration_in_beats)
NOTE_FREQS = {
    "C4": 261.63, "D4": 293.66, "E4": 329.63, "F4": 349.23,
    "G4": 392.00, "A4": 440.00, "B4": 493.88, "C5": 523.25,
    "E5": 659.25, "G5": 783.99, "REST": 0.0,
}

MELODY = [
    "C4", "E4", "G4", "C5", "G4", "E4", "C4", "E4",
    "F4", "A4", "C5", "F4", "C5", "A4", "F4", "A4",
    "G4", "B4", "D4".replace("D4", "D4"), "G4", "D4", "B4", "G4", "B4",
    "C4", "E4", "G4", "C5", "E5", "C5", "G4", "E4",
]
BEAT_DURATION = 0.18  # seconds per note -> upbeat tempo


def square_wave_sample(freq, t, volume=0.18):
    if freq <= 0:
        return 0.0
    period = 1.0 / freq
    phase = (t % period) / period
    return volume if phase < 0.5 else -volume


def render():
    samples = []
    for note in MELODY:
        freq = NOTE_FREQS[note]
        n_samples = int(SAMPLE_RATE * BEAT_DURATION)
        for i in range(n_samples):
            t = i / SAMPLE_RATE
            # simple fade in/out per note to avoid clicks
            fade = min(1.0, i / 200.0, (n_samples - i) / 200.0)
            val = square_wave_sample(freq, t) * fade
            samples.append(val)

    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with wave.open(OUT_PATH, "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        frames = b"".join(struct.pack("<h", int(max(-1.0, min(1.0, s)) * 32767)) for s in samples)
        wf.writeframes(frames)

    print(f"Wrote {OUT_PATH}")


if __name__ == "__main__":
    render()
