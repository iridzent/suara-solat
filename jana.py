"""Jana klip pengumuman waktu solat (suara Yasmin, ms-MY) dalam format yang diterima Alexa."""
import asyncio, pathlib, subprocess, sys
import edge_tts

SUARA = "ms-MY-YasminNeural"
SA = ["kosong", "satu", "dua", "tiga", "empat", "lima", "enam", "tujuh", "lapan", "sembilan", "sepuluh", "sebelas", "dua belas"]
# Julat minit (jam*60+minit) lebih luas daripada waktu sebenar di zon JHR04 sepanjang tahun
JULAT = {
    "subuh": ("Subuh", "pagi", 5 * 60 + 25, 6 * 60 + 20),
    "zohor": ("Zohor", "tengah hari", 12 * 60 + 45, 13 * 60 + 30),
    "asar": ("Asar", "petang", 16 * 60, 16 * 60 + 55),
    "maghrib": ("Maghrib", "malam", 18 * 60 + 45, 19 * 60 + 35),
    "isyak": ("Isyak", "malam", 19 * 60 + 55, 20 * 60 + 50),
}

def sebut(n):
    if n < 13 and n != 12: return SA[n]
    if n < 20: return SA[n - 10] + " belas"
    return SA[n // 10] + " puluh" + (" " + SA[n % 10] if n % 10 else "")

def ayat(nama, masa, t):
    j, m = divmod(t, 60)
    j = j - 12 if j > 12 else j
    minit = "" if m == 0 else (" kosong " + SA[m] if m < 10 else " " + sebut(m))
    return f"Telah masuk waktu {nama}, pada pukul {SA[j]}{minit} {masa}."

def senarai():
    for kod, (nama, masa, a, b) in JULAT.items():
        for t in range(a, b + 1):
            yield f"{kod}_{t // 60:02d}{t % 60:02d}", ayat(nama, masa, t)
    for kod, (nama, *_ ) in JULAT.items():
        yield f"{kod}", f"Telah masuk waktu {nama}."
    yield "ujian", "Ini ujian. Telah masuk waktu Maghrib, pada pukul tujuh tiga belas malam."

async def satu(kunci, fail, teks, had):
    keluar = pathlib.Path("suara") / f"{fail}.mp3"
    if keluar.exists(): return
    async with had:
        mentah = keluar.with_suffix(".tmp")
        for cuba in range(5):
            try:
                await edge_tts.Communicate(teks, SUARA, rate="-8%").save(str(mentah)); break
            except Exception as e:
                if cuba == 4: raise
                await asyncio.sleep(3 * (cuba + 1))
        # Alexa: MP3 (MPEG-2), 48 kbps, 24 kHz
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "mp3", "-i", str(mentah), "-af", "loudnorm=I=-16:TP=-1.5",
                        "-ac", "2", "-c:a", "libmp3lame", "-b:a", "48k", "-ar", "24000", "-write_xing", "0", str(keluar)], check=True)
        mentah.unlink()

async def main():
    pathlib.Path("suara").mkdir(exist_ok=True)
    had = asyncio.Semaphore(4)
    await asyncio.gather(*(satu(None, f, t, had) for f, t in senarai()))
    print(len(list(pathlib.Path("suara").glob("*.mp3"))), "klip")

if __name__ == "__main__":
    if "--senarai" in sys.argv:
        for f, t in senarai(): print(f, "|", t)
    else: asyncio.run(main())
