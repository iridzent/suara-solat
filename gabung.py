"""Gabung loceng ala airport + suara (suara/*.mp3) + loceng penutup -> klip/*.mp3"""
import pathlib, subprocess, wave
from concurrent.futures import ThreadPoolExecutor
import numpy as np
SR = 24000

def loceng(nada, jarak=0.42, ekor=1.5, kuat=0.30):
    x = np.zeros(int(SR * (jarak * (len(nada) - 1) + ekor)))
    for i, f in enumerate(nada):
        a = int(SR * jarak * i); t = np.arange(len(x) - a) / SR
        n = np.sin(2*np.pi*f*t)*np.exp(-2.6*t) + .28*np.sin(2*np.pi*2*f*t)*np.exp(-4*t) + .10*np.sin(2*np.pi*4*f*t)*np.exp(-9*t)
        x[a:] += n * np.minimum(1, t / .006)
    h = int(SR * .35); x[-h:] *= np.linspace(1, 0, h)
    return x / np.abs(x).max() * kuat

def simpan(nama, x):
    with wave.open(nama, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype("<i2").tobytes())

E5, G5, C6, G4 = 659.26, 783.99, 1046.5, 392.0
simpan("/tmp/buka.wav", loceng([523.25, E5, G5, C6]))
simpan("/tmp/tutup.wav", loceng([C6, G5, E5, 523.25]))
pathlib.Path("klip").mkdir(exist_ok=True)

def satu(f):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "/tmp/buka.wav", "-i", str(f), "-i", "/tmp/tutup.wav", "-filter_complex",
        "[0]aformat=channel_layouts=stereo[a];[1]aresample=24000,aformat=channel_layouts=stereo[b];[2]aformat=channel_layouts=stereo[c];[a][b][c]concat=n=3:v=0:a=1",
        "-c:a", "libmp3lame", "-b:a", "48k", "-ar", "24000", "-write_xing", "0", f"klip/{f.name}"], check=True)
with ThreadPoolExecutor(8) as p: list(p.map(satu, sorted(pathlib.Path("suara").glob("*.mp3"))))
print(len(list(pathlib.Path("klip").glob("*.mp3"))), "klip")
