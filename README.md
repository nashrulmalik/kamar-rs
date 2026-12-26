# kamar-rs

Dashboard ketersediaan tempat tidur (non-Covid) rumah sakit di Kabupaten Banyumas. Isi "Bed Detail" semua RS tampil dalam satu halaman. Sumber: [SIRANAP Kemenkes](https://keslan.kemkes.go.id/app/siranap/rumah_sakit?jenis=2&propinsi=33prop&kabkota=3302).

- `scrape.py` mengambil daftar dan detail RS, lalu menulis `site/data/beds.json`.
- `site/index.html` adalah dashboard-nya.
- `.github/workflows/deploy.yml` mengambil data dan men-deploy ke GitHub Pages dua kali per jam dan setiap push ke `main`.

Aktifkan sekali di **Settings → Pages → Source: GitHub Actions**. Untuk kabupaten lain, ubah `QUERY` di `scrape.py`, judul, dan tautan sumber di `site/index.html`.

Jalankan lokal:

```sh
python3 scrape.py site/data/beds.json
python3 -m http.server -d site
```
