"""Generate temporary placeholder WAVs for M5 (clearly marked placeholder, not original audio)."""
import math, os, random, struct, wave

out = r"G:\CBJQ_UE5\Evidence\m5\audio_src"
os.makedirs(out, exist_ok=True)
SR = 48000

def write(name, dur, fn):
    n = int(SR * dur)
    with wave.open(os.path.join(out, name + ".wav"), "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        frames = bytearray()
        for i in range(n):
            t = i / SR
            v = max(-1.0, min(1.0, fn(t, dur)))
            frames += struct.pack("<h", int(v * 30000))
        w.writeframes(frames)

random.seed(7)
write("SFX_Fire", 0.16, lambda t, d: (random.uniform(-1, 1) * 0.6 + math.sin(2 * math.pi * (900 - 4000 * t) * t) * 0.4) * math.exp(-t * 28))
write("SFX_Hit", 0.12, lambda t, d: (math.sin(2 * math.pi * 180 * t) * 0.7 + random.uniform(-1, 1) * 0.3) * math.exp(-t * 40))
write("SFX_Skill", 0.45, lambda t, d: math.sin(2 * math.pi * (300 + 1400 * t) * t) * 0.5 * (1 - t / d) + math.sin(2 * math.pi * 600 * t) * 0.2)
write("SFX_Voice", 0.25, lambda t, d: math.sin(2 * math.pi * (420 + 80 * math.sin(2 * math.pi * 6 * t)) * t) * 0.35 * (1 - t / d))
print("generated 4 wavs in", out)
