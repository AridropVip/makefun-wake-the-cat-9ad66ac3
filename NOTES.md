# NOTES — u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3

- Bounty: World's Worst Alarm Clock: Wake the Cat
- Deadline: 2026-12-20 04:55 WIB
- Judul usulan: The Bubble Wins
- Repo usulan: AridropVip/makefun-wake-the-cat-9ad66ac3
- Jenis: gambar
- Cap: PNG/JPEG ≤1024x1024, ≤1 MiB (1.048.576 byte), tanpa teks/caption

## Gambar final

- Jam alarm frantik (lonceng bergetar, megafon, keringat, garis gerak, gelombang suara) vs kucing oranye tidur pulas di dalam gelembung kedap suara; gelombang suara memantul di gelembung, kaki kucing menutup telinga.
- Tanpa teks, angka, huruf, logo, atau caption di gambar (muka jam hanya titik penanda dan jarum).
- Digambar prosedural oleh main.py hanya dengan stdlib Python (zlib/struct/math), deterministik.
- Deterministik, tanpa dependensi/jaringan/secret: ya

## Validasi lokal

LULUS: `python3 main.py` exit 0 dua kali (~3,3 dtk/run lokal), output byte-identik (sha256 7504afd4cb1f…); `output/entry.png` PNG valid 1024x1024, 63.025 byte (≤1.048.576). Inspeksi visual: jam alarm merah berlonceng emas + megafon + gelombang suara + keringat vs kucing oranye tidur mata terpejam, kaki menutup telinga, di dalam gelembung; tidak ada teks/huruf/angka/logo/caption. Stdlib saja (math/struct/zlib). Di grader menulis ke `/output/entry.png`.

## Hambatan

Tidak ada; belum push/bundle/submit.
