# Gacha Legenda Nusantara (Versi Web)

Aplikasi simulasi *gacha* bertema tokoh legenda Nusantara, dibuat untuk tugas Pertemuan 21 mata kuliah Algoritma dan Pemrograman II, Teknik Informatika, Universitas Pamulang.

Server ditulis dengan pustaka standar Python (`http.server`), tanpa Flask atau *library* tambahan. Tampilan memakai HTML, CSS, dan JavaScript biasa, dan bisa dibuka dari laptop maupun HP.

## Fitur
- Tarik 1x (160 Permata) dan 10x (1.600 Permata), peluang SSR 3%, SR 17%, R 80%
- *Pity*: SSR dijamin pada tarikan ke-50, tarikan 10x dijamin minimal satu SR
- Penghasilan Permata pasif dari kartu yang dimiliki (sesuai rarity dan level)
- Hadiah harian, Kuis Legenda, dan kode hadiah
- Koleksi diurutkan dengan *insertion sort*, validasi dengan *regular expression*
- Data tersimpan otomatis ke JSON dan CSV, file rusak ditangani dengan *try-except*

## Cara Menjalankan
1. Pasang Python 3 (centang "Add Python to PATH" di Windows).
2. Jalankan di terminal:
   ```
   python server.py
   ```
3. Buka `http://localhost:8000` di browser laptop.
4. Dari HP: sambungkan ke WiFi yang sama, lalu buka alamat "Buka di HP" yang tampil di terminal.

Data permainan tersimpan di folder `data/` (dibuat otomatis).

## Struktur
```
server.py          server dan logika gacha
static/index.html  halaman aplikasi
static/style.css   tampilan
static/app.js      interaksi di browser
tests/test_web.py  pengujian
```

## Pembuat
Marchel Dwi Putra, 03TPLP004, Universitas Pamulang
