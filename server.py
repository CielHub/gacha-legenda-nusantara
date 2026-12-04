"""Gacha Legenda Nusantara versi Web - server lokal dengan Python standar.

Cara menjalankan : python server.py, lalu buka http://localhost:8000
Dari HP         : sambungkan ke WiFi yang sama, buka alamat jaringan yang tercetak.

Materi yang diterapkan:
- Sorting    : insertion sort untuk mengurutkan koleksi kartu
- Try-except : penanganan file simpanan rusak dan permintaan yang salah
- Regex      : validasi nama pemain dan format kode hadiah
- Berkas     : progres disimpan ke JSON, koleksi dan riwayat ke CSV
Versi 2: 30 karakter, ilustrasi kartu, dan animasi kotak pusaka saat menarik.
Server hanya memakai pustaka bawaan Python (tanpa Flask, tanpa instalasi).
Tidak ada uang sungguhan; Permata hanya mata uang simulasi.
"""
import csv
import json
import os
import random
import re
import socket
import threading
import time
from datetime import datetime
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

# ======================== KONFIGURASI ========================
FOLDER = os.path.dirname(os.path.abspath(__file__))
FOLDER_STATIS = os.path.join(FOLDER, "static")
FOLDER_GAMBAR = os.path.join(FOLDER_STATIS, "img")
FOLDER_DATA = os.path.join(FOLDER, "data")
FILE_SIMPAN = os.path.join(FOLDER_DATA, "simpan_gacha.json")
FILE_KOLEKSI = os.path.join(FOLDER_DATA, "koleksi.csv")
FILE_RIWAYAT = os.path.join(FOLDER_DATA, "riwayat.csv")
PORT = 8000

PERMATA_AWAL = 1600
HARGA_1X = 160
HARGA_10X = 1600
BATAS_PITY = 50                 # tarikan ke-50 tanpa SSR pasti SSR
LEVEL_MAKS = 5
PELUANG = {"SSR": 3, "SR": 17, "R": 80}          # dalam persen
URUTAN_RARITY = {"SSR": 0, "SR": 1, "R": 2}

# penghasilan pasif tiap kartu: rarity -> (Permata, setiap n detik), dikali level
PENGHASILAN = {"SSR": (10, 10), "SR": (5, 15), "R": (2, 20)}
BATAS_JEDA = 30                 # detik maksimal yang dihitung bila halaman ditutup
NILAI_DUPLIKAT = {"SSR": 160, "SR": 48, "R": 16}  # kartu Lv 5 ditukar Permata
HADIAH_HARIAN = 480
HADIAH_KUIS = 80
BATAS_KUIS = 5                  # soal kuis per hari

POLA_NAMA = re.compile(r"^[A-Za-z][A-Za-z0-9_]{2,14}$")
POLA_KODE = re.compile(r"^[A-Z]{4}-\d{4}-[A-Z0-9]{4}$")
KODE_HADIAH = {"NUSA-2026-AB12": 1600, "UNPM-2026-TPL4": 800, "GACH-0303-SSR1": 480}

KARAKTER = [
    # (nama, rarity, julukan)
    ("Gatotkaca", "SSR", "Otot Kawat Tulang Besi"),
    ("Nyi Roro Kidul", "SSR", "Ratu Pantai Selatan"),
    ("Si Pitung", "SSR", "Jagoan Betawi"),
    ("Hang Tuah", "SSR", "Laksamana Lautan"),
    ("Prabu Siliwangi", "SSR", "Raja Pajajaran"),
    ("Arjuna", "SSR", "Pemanah Pandawa"),
    ("Sangkuriang", "SR", "Penendang Perahu"),
    ("Dayang Sumbi", "SR", "Putri Awet Muda"),
    ("Roro Jonggrang", "SR", "Putri Seribu Candi"),
    ("Timun Mas", "SR", "Gadis Pemberani"),
    ("Jaka Tarub", "SR", "Pencari Selendang"),
    ("Calon Arang", "SR", "Penyihir Girah"),
    ("Bandung Bondowoso", "SR", "Pembangun Candi"),
    ("Aji Saka", "SR", "Pembawa Aksara"),
    ("Putri Mandalika", "SR", "Putri Nyale"),
    ("Raden Kian Santang", "SR", "Pangeran Pajajaran"),
    ("Si Kancil", "R", "Si Cerdik"),
    ("Malin Kundang", "R", "Anak Durhaka"),
    ("Lutung Kasarung", "R", "Pangeran Kera"),
    ("Keong Mas", "R", "Putri Cangkang"),
    ("Ande Ande Lumut", "R", "Pemuda Desa"),
    ("Bawang Putih", "R", "Gadis Baik Hati"),
    ("Bawang Merah", "R", "Saudari Iri"),
    ("Si Kabayan", "R", "Pemalas Jenaka"),
    ("Si Pahit Lidah", "R", "Lidah Bertuah"),
    ("Si Lancang", "R", "Saudagar Riau"),
    ("Putri Tangguk", "R", "Petani Jambi"),
    ("Toba (Samosir)", "R", "Nelayan Danau Toba"),
    ("Darmi (Batu Menangis)", "R", "Gadis Pesolek"),
    ("Si Kelingking", "R", "Si Kecil Sakti"),
]

SOAL_KUIS = [
    # (pertanyaan, [jawaban benar, pilihan lain, ...])
    ("Gunung apa yang terbentuk dari perahu yang ditendang Sangkuriang?",
     ["Tangkuban Perahu", "Merapi", "Bromo", "Rinjani"]),
    ("Siapakah ibu dari Sangkuriang?",
     ["Dayang Sumbi", "Roro Jonggrang", "Nyi Roro Kidul", "Bawang Putih"]),
    ("Kisah Roro Jonggrang berkaitan dengan candi apa?",
     ["Candi Prambanan", "Candi Borobudur", "Candi Mendut", "Candi Muara Takus"]),
    ("Malin Kundang dikutuk ibunya menjadi apa?",
     ["Batu", "Pohon", "Burung", "Ikan"]),
    ("Raksasa yang mengejar Timun Mas bernama?",
     ["Buto Ijo", "Rahwana", "Kumbakarna", "Buto Cakil"]),
    ("Jaka Tarub mengambil selendang milik bidadari bernama?",
     ["Nawang Wulan", "Dewi Sri", "Dewi Kunti", "Dayang Sumbi"]),
    ("Si Pitung adalah jagoan dari masyarakat?",
     ["Betawi", "Bugis", "Minangkabau", "Bali"]),
    ("Hang Tuah adalah laksamana dari kesultanan?",
     ["Melaka", "Demak", "Ternate", "Banten"]),
    ("Siapakah ayah dari Gatotkaca?",
     ["Bima", "Arjuna", "Yudistira", "Nakula"]),
    ("Kesaktian Gatotkaca yang terkenal adalah?",
     ["Terbang tanpa sayap", "Menghilang di air", "Berubah menjadi naga", "Membaca pikiran"]),
    ("Nyi Roro Kidul dikenal sebagai penguasa?",
     ["Laut Selatan Jawa", "Selat Malaka", "Danau Toba", "Laut Banda"]),
    ("Dalam dongeng, Si Kancil dikenal sebagai hewan yang?",
     ["Cerdik", "Pemalas", "Sombong", "Penakut"]),
    ("Keong Mas sebenarnya adalah seorang putri bernama?",
     ["Candra Kirana", "Purbasari", "Nawang Wulan", "Dayang Sumbi"]),
    ("Lutung Kasarung menolong putri bernama?",
     ["Purbasari", "Purbararang", "Candra Kirana", "Klenting Kuning"]),
    ("Calon Arang adalah janda sakti dari desa?",
     ["Girah", "Tumapel", "Trowulan", "Pajajaran"]),
    ("Kisah Calon Arang terjadi pada masa pemerintahan raja?",
     ["Airlangga", "Hayam Wuruk", "Ken Arok", "Sultan Agung"]),
    ("Ande Ande Lumut akhirnya memilih gadis bernama?",
     ["Klenting Kuning", "Klenting Merah", "Klenting Biru", "Purbasari"]),
    ("Si Kabayan adalah tokoh cerita rakyat dari?",
     ["Sunda (Jawa Barat)", "Betawi", "Bali", "Aceh"]),
    ("Labu kecil yang dipilih Bawang Putih ternyata berisi?",
     ["Emas dan perhiasan", "Ular dan kalajengking", "Beras", "Air laut"]),
    ("Prabu Siliwangi dikenal sebagai raja dari kerajaan?",
     ["Pajajaran", "Majapahit", "Sriwijaya", "Mataram"]),
    ("Hewan yang sering dikaitkan dengan Prabu Siliwangi adalah?",
     ["Harimau", "Gajah", "Naga", "Kuda"]),
    ("Arjuna termasuk dalam kelompok lima bersaudara yang disebut?",
     ["Pandawa", "Kurawa", "Punakawan", "Wali Songo"]),
    ("Senjata andalan Arjuna adalah?",
     ["Busur dan panah", "Gada", "Trisula", "Kujang"]),
    ("Roro Jonggrang meminta Bandung Bondowoso membangun berapa candi dalam semalam?",
     ["Seribu candi", "Seratus candi", "Sepuluh candi", "Lima ratus candi"]),
    ("Dalam legenda, Aji Saka dikenal sebagai asal-usul?",
     ["Aksara Jawa (Hanacaraka)", "Gamelan", "Batik", "Wayang kulit"]),
    ("Raja raksasa pemakan manusia yang dikalahkan Aji Saka bernama?",
     ["Dewata Cengkar", "Buto Ijo", "Rahwana", "Batara Kala"]),
    ("Putri Mandalika dipercaya menjelma menjadi?",
     ["Cacing laut (nyale)", "Ikan duyung", "Burung camar", "Batu karang"]),
    ("Putri Mandalika adalah legenda dari pulau?",
     ["Lombok", "Bali", "Sumbawa", "Flores"]),
    ("Raden Kian Santang dikenal sebagai putra dari?",
     ["Prabu Siliwangi", "Hayam Wuruk", "Airlangga", "Ken Arok"]),
    ("Kesaktian Si Pahit Lidah adalah?",
     ["Ucapannya bisa mengubah sesuatu menjadi batu", "Terbang tanpa sayap",
      "Kebal semua senjata", "Menghilang di kegelapan"]),
    ("Si Lancang adalah cerita rakyat dari daerah?",
     ["Riau", "Aceh", "Bengkulu", "Banten"]),
    ("Cerita Putri Tangguk berasal dari daerah?",
     ["Jambi", "Lampung", "Kalimantan Timur", "Sulawesi Selatan"]),
    ("Ikan yang ditangkap Toba berubah menjadi?",
     ["Seorang perempuan cantik", "Seekor naga", "Sebongkah emas", "Sebuah perahu"]),
    ("Siapakah nama anak Toba dalam legenda Danau Toba?",
     ["Samosir", "Sigale-gale", "Malin", "Sangkuriang"]),
    ("Di akhir legenda Batu Menangis, Darmi berubah menjadi?",
     ["Batu", "Pohon beringin", "Burung", "Mata air"]),
    ("Si Kelingking diberi nama demikian karena tubuhnya?",
     ["Sebesar jari kelingking", "Sangat tinggi", "Berwarna emas", "Bersisik ikan"]),
]


# ======================== FUNGSI BANTU ========================
def insertion_sort(data, kunci):
    """Mengurutkan list secara ascending berdasarkan fungsi kunci (insertion sort)."""
    hasil = list(data)
    for i in range(1, len(hasil)):
        item = hasil[i]
        j = i - 1
        while j >= 0 and kunci(hasil[j]) > kunci(item):
            hasil[j + 1] = hasil[j]
            j -= 1
        hasil[j + 1] = item
    return hasil


def nama_gambar(nama):
    """Nama file ilustrasi, contoh 'Toba (Samosir)' -> 'img/toba-samosir.webp'."""
    slug = re.sub(r"[^a-z0-9]+", "-", nama.lower()).strip("-")
    return f"img/{slug}.webp"


def gambar_kartu(nama):
    """Alamat ilustrasi bila filenya ada; string kosong agar halaman memakai inisial."""
    alamat = nama_gambar(nama)
    return alamat if os.path.exists(os.path.join(FOLDER_STATIS, alamat)) else ""


def inisial(nama):
    """Mengambil huruf depan maksimal dua kata, contoh 'Si Pitung' -> 'SP'."""
    kata_nama = nama.split("(")[0].split()           # abaikan keterangan dalam kurung
    return "".join(kata[0] for kata in kata_nama[:2]).upper()


# ======================== LOGIKA GACHA ========================
class MesinGacha:
    def __init__(self):
        self.acak = random.Random()
        self.data_baru()

    def data_baru(self):
        self.pemain = "Pemain"
        self.permata = PERMATA_AWAL
        self.pity = 0
        self.total_tarik = 0
        self.permata_terpakai = 0
        self.kode_terpakai = []
        self.koleksi = {}           # nama -> jumlah kartu yang didapat
        self.riwayat = []           # [waktu, nama, rarity]
        self.tanggal_klaim = ""     # tanggal terakhir klaim hadiah harian
        self.kuis_tanggal = ""
        self.kuis_terpakai = []     # nomor soal yang sudah dijawab hari ini
        self.jumlah_tukar = 0       # kartu duplikat yang ditukar Permata
        self.sumber = {"pasif": 0, "harian": 0, "kuis": 0, "duplikat": 0, "kode": 0}
        self.akumulasi = {"SSR": 0.0, "SR": 0.0, "R": 0.0}   # detik yang terkumpul
        self.terakhir_detak = None

    def hari_ini(self):
        return datetime.now().strftime("%Y-%m-%d")

    # ---------- penyimpanan ----------
    def simpan(self):
        progres = {
            "pemain": self.pemain, "permata": self.permata, "pity": self.pity,
            "total_tarik": self.total_tarik, "permata_terpakai": self.permata_terpakai,
            "kode_terpakai": self.kode_terpakai, "tanggal_klaim": self.tanggal_klaim,
            "kuis_tanggal": self.kuis_tanggal, "kuis_terpakai": self.kuis_terpakai,
            "jumlah_tukar": self.jumlah_tukar, "sumber": self.sumber,
        }
        os.makedirs(FOLDER_DATA, exist_ok=True)
        with open(FILE_SIMPAN, "w", encoding="utf-8") as f:
            json.dump(progres, f, indent=2)
        with open(FILE_KOLEKSI, "w", newline="", encoding="utf-8") as f:
            tulis = csv.writer(f)
            tulis.writerow(["nama", "rarity", "jumlah", "level"])
            for nama, jumlah in self.koleksi.items():
                tulis.writerow([nama, self.rarity_dari(nama), jumlah, self.level(nama)])
        with open(FILE_RIWAYAT, "w", newline="", encoding="utf-8") as f:
            tulis = csv.writer(f)
            tulis.writerow(["waktu", "nama", "rarity"])
            tulis.writerows(self.riwayat)

    def muat(self):
        """Memuat data. Mengembalikan pesan peringatan bila file rusak, atau None."""
        if not os.path.exists(FILE_SIMPAN):
            return None
        try:
            with open(FILE_SIMPAN, encoding="utf-8") as f:
                progres = json.load(f)
            self.pemain = progres["pemain"]
            self.permata = int(progres["permata"])
            self.pity = int(progres["pity"])
            self.total_tarik = int(progres["total_tarik"])
            self.permata_terpakai = int(progres["permata_terpakai"])
            self.kode_terpakai = list(progres["kode_terpakai"])
            # kunci baru memakai .get() agar file simpanan versi lama tetap terbaca
            self.tanggal_klaim = str(progres.get("tanggal_klaim", ""))
            self.kuis_tanggal = str(progres.get("kuis_tanggal", ""))
            self.kuis_terpakai = [int(n) for n in progres.get("kuis_terpakai", [])]
            self.jumlah_tukar = int(progres.get("jumlah_tukar", 0))
            for kunci, nilai in progres.get("sumber", {}).items():
                if kunci in self.sumber:
                    self.sumber[kunci] = int(nilai)
            self.koleksi = {}
            if os.path.exists(FILE_KOLEKSI):
                with open(FILE_KOLEKSI, newline="", encoding="utf-8") as f:
                    for baris in csv.DictReader(f):
                        self.koleksi[baris["nama"]] = int(baris["jumlah"])
            self.riwayat = []
            if os.path.exists(FILE_RIWAYAT):
                with open(FILE_RIWAYAT, newline="", encoding="utf-8") as f:
                    for baris in csv.DictReader(f):
                        self.riwayat.append([baris["waktu"], baris["nama"], baris["rarity"]])
            return None
        except (json.JSONDecodeError, KeyError, ValueError, TypeError, AttributeError) as e:
            self.data_baru()
            return f"File simpanan rusak ({type(e).__name__}). Permainan dimulai dari awal."

    # ---------- info kartu ----------
    def rarity_dari(self, nama):
        for n, r, _ in KARAKTER:
            if n == nama:
                return r
        return "R"

    def level(self, nama):
        jumlah = self.koleksi.get(nama, 0)
        return min(jumlah, LEVEL_MAKS)

    # ---------- tarikan ----------
    def acak_rarity(self):
        angka = self.acak.uniform(0, 100)
        if angka < PELUANG["SSR"]:
            return "SSR"
        if angka < PELUANG["SSR"] + PELUANG["SR"]:
            return "SR"
        return "R"

    def satu_tarikan(self, paksa_minimal_sr=False):
        self.pity += 1
        if self.pity >= BATAS_PITY:
            rarity = "SSR"
        else:
            rarity = self.acak_rarity()
            if paksa_minimal_sr and rarity == "R":
                rarity = "SR"
        if rarity == "SSR":
            self.pity = 0
        pilihan = [k for k in KARAKTER if k[1] == rarity]
        nama, _, julukan = self.acak.choice(pilihan)
        baru = nama not in self.koleksi
        tukar = 0
        if self.level(nama) >= LEVEL_MAKS:
            # kartu sudah Lv 5: duplikat ditukar menjadi Permata
            tukar = NILAI_DUPLIKAT[rarity]
            self.permata += tukar
            self.sumber["duplikat"] += tukar
            self.jumlah_tukar += 1
        else:
            self.koleksi[nama] = self.koleksi.get(nama, 0) + 1
        self.total_tarik += 1
        self.riwayat.append([datetime.now().strftime("%d-%m-%Y %H:%M:%S"), nama, rarity])
        return {"nama": nama, "rarity": rarity, "julukan": julukan,
                "baru": baru, "level": self.level(nama), "tukar": tukar}

    def tarik(self, kali):
        if kali not in (1, 10):
            raise ValueError("Jumlah tarikan hanya 1 atau 10.")
        harga = HARGA_10X if kali == 10 else HARGA_1X
        if self.permata < harga:
            raise ValueError(f"Permata kurang {harga - self.permata}. Tunggu penghasilan "
                             "kartu, klaim hadiah harian, atau ikuti kuis.")
        self.permata -= harga
        self.permata_terpakai += harga
        hasil = [self.satu_tarikan() for _ in range(kali)]
        if kali == 10 and all(h["rarity"] == "R" for h in hasil):
            # jaminan 10x: kartu terakhir diganti minimal SR
            self.batalkan_terakhir(hasil[-1])
            hasil[-1] = self.satu_tarikan(paksa_minimal_sr=True)
        return hasil

    def batalkan_terakhir(self, kartu):
        self.riwayat.pop()
        if kartu["tukar"]:
            self.permata -= kartu["tukar"]
            self.sumber["duplikat"] -= kartu["tukar"]
            self.jumlah_tukar -= 1
        else:
            self.koleksi[kartu["nama"]] -= 1
            if self.koleksi[kartu["nama"]] == 0:
                del self.koleksi[kartu["nama"]]
        self.total_tarik -= 1
        self.pity -= 1

    # ---------- sumber Permata ----------
    def penghasilan(self, rarity):
        """Permata yang dihasilkan semua kartu ber-rarity tertentu dalam satu putaran."""
        jumlah, _ = PENGHASILAN[rarity]
        return sum(jumlah * self.level(nama) for nama, r, _ in KARAKTER
                   if r == rarity and nama in self.koleksi)

    def tambah_pasif(self, rarity):
        tambah = self.penghasilan(rarity)
        self.permata += tambah
        self.sumber["pasif"] += tambah
        return tambah

    def detak(self, sekarang=None):
        """Menambah Permata pasif sesuai waktu sejak detak terakhir (maksimal BATAS_JEDA detik)."""
        sekarang = time.time() if sekarang is None else sekarang
        if self.terakhir_detak is None:
            self.terakhir_detak = sekarang
            return 0
        jeda = min(max(sekarang - self.terakhir_detak, 0), BATAS_JEDA)
        self.terakhir_detak = sekarang
        tambah = 0
        for rarity, (_, detik) in PENGHASILAN.items():
            self.akumulasi[rarity] += jeda
            while self.akumulasi[rarity] >= detik:
                self.akumulasi[rarity] -= detik
                tambah += self.tambah_pasif(rarity)
        return tambah

    def penghasilan_per_menit(self):
        total = 0
        for rarity, (_, detik) in PENGHASILAN.items():
            total += self.penghasilan(rarity) * 60 / detik
        return round(total)

    def klaim_harian(self):
        if self.tanggal_klaim == self.hari_ini():
            raise ValueError("Hadiah harian hari ini sudah diklaim. Kembali lagi besok!")
        self.tanggal_klaim = self.hari_ini()
        self.permata += HADIAH_HARIAN
        self.sumber["harian"] += HADIAH_HARIAN
        return HADIAH_HARIAN

    def sisa_kuis(self):
        if self.kuis_tanggal != self.hari_ini():
            self.kuis_tanggal = self.hari_ini()
            self.kuis_terpakai = []
        return BATAS_KUIS - len(self.kuis_terpakai)

    def ambil_soal(self):
        """Mengembalikan (nomor, pertanyaan, pilihan acak) dari soal yang belum dijawab hari ini."""
        if self.sisa_kuis() <= 0:
            raise ValueError(f"Kuis hari ini sudah selesai ({BATAS_KUIS}/{BATAS_KUIS}). "
                             "Kembali lagi besok!")
        tersedia = [i for i in range(len(SOAL_KUIS)) if i not in self.kuis_terpakai]
        nomor = self.acak.choice(tersedia)
        pertanyaan, pilihan = SOAL_KUIS[nomor]
        pilihan = list(pilihan)
        self.acak.shuffle(pilihan)
        return nomor, pertanyaan, pilihan

    def jawab_kuis(self, nomor, jawaban):
        """Mengembalikan (benar, jawaban_benar). Hadiah diberikan bila jawaban benar."""
        if self.sisa_kuis() <= 0 or nomor in self.kuis_terpakai:
            raise ValueError("Soal ini tidak dapat dijawab lagi.")
        self.kuis_terpakai.append(nomor)
        benar = SOAL_KUIS[nomor][1][0]
        if jawaban == benar:
            self.permata += HADIAH_KUIS
            self.sumber["kuis"] += HADIAH_KUIS
            return True, benar
        return False, benar

    # ---------- kode hadiah ----------
    def tukar_kode(self, kode):
        kode = kode.strip().upper()
        if not POLA_KODE.match(kode):
            raise ValueError("Format kode salah. Contoh: NUSA-2026-AB12")
        if kode not in KODE_HADIAH:
            raise ValueError("Kode tidak ditemukan.")
        if kode in self.kode_terpakai:
            raise ValueError("Kode sudah pernah dipakai.")
        self.kode_terpakai.append(kode)
        self.permata += KODE_HADIAH[kode]
        self.sumber["kode"] += KODE_HADIAH[kode]
        return KODE_HADIAH[kode]

    def ganti_nama(self, nama):
        nama = nama.strip()
        if not POLA_NAMA.match(nama):
            raise ValueError("Nama 3-15 karakter, diawali huruf, hanya huruf/angka/_")
        self.pemain = nama

    def daftar_koleksi(self, urut="rarity", saring="Semua"):
        """Seluruh kartu (dimiliki maupun belum), diurutkan dengan insertion sort."""
        kartu = []
        for nama, rarity, julukan in KARAKTER:
            if saring in PELUANG and rarity != saring:
                continue
            jumlah, detik = PENGHASILAN[rarity]
            kartu.append({"nama": nama, "rarity": rarity, "julukan": julukan,
                          "inisial": inisial(nama), "gambar": gambar_kartu(nama), "jumlah": self.koleksi.get(nama, 0),
                          "level": self.level(nama), "hasil": jumlah * self.level(nama),
                          "detik": detik})
        if urut == "nama":
            return insertion_sort(kartu, lambda k: k["nama"])
        if urut == "level":
            return insertion_sort(kartu, lambda k: (-k["level"], URUTAN_RARITY[k["rarity"]]))
        return insertion_sort(kartu, lambda k: (URUTAN_RARITY[k["rarity"]], k["jumlah"] == 0, k["nama"]))

    def statistik(self):
        hitung = {"SSR": 0, "SR": 0, "R": 0}
        for _, _, rarity in self.riwayat:
            hitung[rarity] += 1
        return hitung


# ======================== SERVER WEB ========================
mesin = MesinGacha()
gembok = threading.Lock()          # mencegah dua permintaan mengubah data bersamaan
pesan_muat = mesin.muat()


def ringkasan():
    """Data utama yang dikirim ke halaman setiap kali ada permintaan."""
    tambah = mesin.detak()
    if tambah:
        mesin.simpan()
    sisa_pity = BATAS_PITY - mesin.pity
    return {"pemain": mesin.pemain, "permata": mesin.permata, "tambah": tambah,
            "per_menit": mesin.penghasilan_per_menit(), "pity": mesin.pity,
            "sisa_pity": sisa_pity, "total_tarik": mesin.total_tarik,
            "sisa_kuis": mesin.sisa_kuis(), "batas_kuis": BATAS_KUIS,
            "harian_siap": mesin.tanggal_klaim != mesin.hari_ini(),
            "harga_1x": HARGA_1X, "harga_10x": HARGA_10X,
            "jumlah_kartu": len(mesin.koleksi), "total_karakter": len(KARAKTER)}


def kartu_hasil(k):
    k = dict(k)
    k["inisial"] = inisial(k["nama"])
    k["gambar"] = gambar_kartu(k["nama"])
    return k


def statistik_lengkap():
    hitung = mesin.statistik()
    total = sum(hitung.values())
    persen = {r: round(n * 100 / total, 1) if total else 0 for r, n in hitung.items()}
    return {"hitung": hitung, "persen": persen, "total": total,
            "terpakai": mesin.permata_terpakai, "sumber": mesin.sumber,
            "jumlah_tukar": mesin.jumlah_tukar, "peluang": PELUANG}


class PenanganPermintaan(SimpleHTTPRequestHandler):
    # tipe file ditetapkan sendiri agar tidak bergantung pada pengaturan Windows
    extensions_map = {".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8",
                      ".js": "application/javascript; charset=utf-8", ".webp": "image/webp",
                      "": "application/octet-stream"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=FOLDER_STATIS, **kwargs)

    def log_message(self, format, *args):
        pass                      # terminal tetap bersih

    def kirim_json(self, data, kode=200):
        isi = json.dumps(data).encode("utf-8")
        self.send_response(kode)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(isi)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(isi)

    def baca_json(self):
        panjang = int(self.headers.get("Content-Length") or 0)
        if panjang > 10000:
            raise ValueError("Permintaan terlalu besar.")
        if panjang == 0:
            return {}
        data = json.loads(self.rfile.read(panjang).decode("utf-8"))
        if not isinstance(data, dict):
            raise ValueError("Format data harus berupa objek JSON.")
        return data

    def do_GET(self):
        global pesan_muat
        alamat = urlparse(self.path)
        if not alamat.path.startswith("/api/"):
            return super().do_GET()
        query = parse_qs(alamat.query)
        with gembok:
            try:
                if alamat.path == "/api/state":
                    data = {"state": ringkasan(), "peringatan": pesan_muat}
                    pesan_muat = None
                elif alamat.path == "/api/koleksi":
                    urut = query.get("urut", ["rarity"])[0]
                    saring = query.get("filter", ["Semua"])[0]
                    data = {"kartu": mesin.daftar_koleksi(urut, saring)}
                elif alamat.path == "/api/riwayat":
                    data = {"riwayat": mesin.riwayat[::-1][:50], "total": len(mesin.riwayat)}
                elif alamat.path == "/api/statistik":
                    data = {"statistik": statistik_lengkap()}
                elif alamat.path == "/api/kuis/soal":
                    nomor, pertanyaan, pilihan = mesin.ambil_soal()
                    data = {"nomor": nomor, "pertanyaan": pertanyaan, "pilihan": pilihan}
                else:
                    return self.kirim_json({"error": "Alamat tidak ditemukan."}, 404)
                data.setdefault("state", ringkasan())
                self.kirim_json(data)
            except ValueError as e:
                self.kirim_json({"error": str(e), "state": ringkasan()}, 400)

    def do_POST(self):
        alamat = urlparse(self.path).path
        with gembok:
            try:
                masukan = self.baca_json()
                if alamat == "/api/tarik":
                    hasil = mesin.tarik(int(masukan.get("kali", 1)))
                    data = {"hasil": [kartu_hasil(k) for k in hasil]}
                elif alamat == "/api/kode":
                    data = {"tambah": mesin.tukar_kode(str(masukan.get("kode", "")))}
                elif alamat == "/api/nama":
                    mesin.ganti_nama(str(masukan.get("nama", "")))
                    data = {"pemain": mesin.pemain}
                elif alamat == "/api/harian":
                    data = {"tambah": mesin.klaim_harian()}
                elif alamat == "/api/kuis/jawab":
                    benar, kunci_jawaban = mesin.jawab_kuis(int(masukan.get("nomor", -1)),
                                                            str(masukan.get("jawaban", "")))
                    data = {"benar": benar, "kunci": kunci_jawaban,
                            "tambah": HADIAH_KUIS if benar else 0}
                else:
                    return self.kirim_json({"error": "Alamat tidak ditemukan."}, 404)
                mesin.simpan()
                data["state"] = ringkasan()
                self.kirim_json(data)
            except json.JSONDecodeError:
                self.kirim_json({"error": "Data JSON tidak valid."}, 400)
            except (ValueError, TypeError) as e:
                self.kirim_json({"error": str(e), "state": ringkasan()}, 400)


def alamat_jaringan():
    """Mencari alamat IP laptop di jaringan WiFi agar bisa dibuka dari HP."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))     # tidak mengirim data, hanya memilih jalur
            return s.getsockname()[0]
    except OSError:
        return None


def main():
    try:
        server = ThreadingHTTPServer(("0.0.0.0", PORT), PenanganPermintaan)
    except OSError:
        print(f"Port {PORT} sedang dipakai. Tutup server lain atau ubah nilai PORT.")
        return
    print("=== Gacha Legenda Nusantara (Web) ===")
    print(f"Buka di laptop : http://localhost:{PORT}")
    ip = alamat_jaringan()
    if ip:
        print(f"Buka di HP     : http://{ip}:{PORT}  (WiFi yang sama)")
    if pesan_muat:
        print("Peringatan     :", pesan_muat)
    print("Tekan Ctrl+C untuk menghentikan server.")
    # Buka browser otomatis sesaat setelah server siap (tidak menghentikan server bila gagal)
    import threading, webbrowser
    threading.Timer(1.0, lambda: webbrowser.open(f"http://localhost:{PORT}")).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer dihentikan. Data sudah tersimpan.")
    finally:
        with gembok:
            mesin.simpan()
        server.server_close()


if __name__ == "__main__":
    main()
