"""Uji Gacha Legenda Nusantara versi Web: logika MesinGacha dan API server."""
import importlib.util, json, os, random, shutil, sys, tempfile, threading, time
import urllib.request, urllib.error
from http.server import ThreadingHTTPServer

ASAL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
tmp = tempfile.mkdtemp()
shutil.copy(os.path.join(ASAL, "server.py"), tmp)
shutil.copytree(os.path.join(ASAL, "static"), os.path.join(tmp, "static"))
spek = importlib.util.spec_from_file_location("server", os.path.join(tmp, "server.py"))
g = importlib.util.module_from_spec(spek); spek.loader.exec_module(g)

hasil = []
def cek(nama, kondisi):
    hasil.append((nama, bool(kondisi))); print(("OK    " if kondisi else "GAGAL ") + nama)

# ---------- 1. logika ----------
m = g.MesinGacha()
m.koleksi = {"Gatotkaca": 3, "Sangkuriang": 1, "Si Kancil": 7, "Keong Mas": 2}
cek("pasif per menit = 242", m.penghasilan_per_menit() == 242)
p0 = m.permata; m.detak(1000.0)
for t in range(1, 13):
    m.detak(1000.0 + 5 * t)            # detak tiap 5 detik selama 60 detik
cek("detak 60 detik = +242", m.permata - p0 == 242 and m.sumber["pasif"] == 242)
p0 = m.permata; m.detak(1060.0 + 3600)   # halaman ditutup 1 jam
cek("jeda panjang dibatasi 30 detik (tanpa penghasilan offline besar)", 0 < m.permata - p0 <= 242 // 2 + 30)

m = g.MesinGacha(); m.hari_ini = lambda: "2026-12-04"
p0 = m.permata; m.klaim_harian()
try:
    m.klaim_harian(); cek("klaim harian kedua ditolak", False)
except ValueError:
    cek("klaim harian kedua ditolak", m.permata - p0 == 480)
m.hari_ini = lambda: "2026-12-05"; m.klaim_harian(); cek("klaim besok boleh", m.permata - p0 == 960)

m = g.MesinGacha(); m.hari_ini = lambda: "2026-12-04"; m.acak = random.Random(3)
dipakai = set(); p0 = m.permata
for i in range(5):
    no, _, pil = m.ambil_soal(); dipakai.add(no)
    m.jawab_kuis(no, g.SOAL_KUIS[no][1][0])
cek("5 soal unik, hadiah 5 x 80", len(dipakai) == 5 and m.permata - p0 == 400)
try:
    m.ambil_soal(); cek("soal ke-6 ditolak", False)
except ValueError:
    cek("soal ke-6 ditolak", True)

m = g.MesinGacha(); m.acak = random.Random(1); m.koleksi = {n: 5 for n, _, _ in g.KARAKTER}
p0 = m.permata; h = m.tarik(10)
cek("duplikat Lv5 ditukar Permata", all(k["tukar"] == g.NILAI_DUPLIKAT[k["rarity"]] for k in h)
    and m.permata == p0 - 1600 + sum(k["tukar"] for k in h))

m = g.MesinGacha(); m.acak = random.Random(2026); m.permata = 10 ** 9
hit = {"SSR": 0, "SR": 0, "R": 0}; jarak = maks = 0; ok10 = True
for _ in range(20000):
    h = m.tarik(10)
    ok10 &= any(k["rarity"] != "R" for k in h)
    for k in h:
        hit[k["rarity"]] += 1; jarak += 1
        if k["rarity"] == "SSR":
            maks = max(maks, jarak); jarak = 0
    m.koleksi = {}; m.riwayat = []
cek(f"200.000 tarikan: pity maks {maks} <= 50", maks <= 50)
cek("setiap 10x minimal 1 SR", ok10)
print("   sebaran:", {r: round(n / 2000, 3) for r, n in hit.items()}, "%")
try:
    g.MesinGacha().tarik(3); cek("tarik 3x ditolak", False)
except ValueError:
    cek("tarik 3x ditolak", True)

urut = g.MesinGacha(); urut.koleksi = {"Si Kancil": 2, "Gatotkaca": 1}
d = urut.daftar_koleksi("nama")
cek("koleksi urut nama (insertion sort)", [k["nama"] for k in d] == sorted(k["nama"] for k in d))
cek("filter SR hanya SR", all(k["rarity"] == "SR" for k in urut.daftar_koleksi("rarity", "SR")))

# ---------- 1b. versi 2: 30 karakter, ilustrasi, kuis ----------
from collections import Counter
jumlah = Counter(r for _, r, _ in g.KARAKTER)
cek("30 karakter: SSR 6, SR 10, R 14", len(g.KARAKTER) == 30 and jumlah == {"SSR": 6, "SR": 10, "R": 14})
cek("nama karakter unik", len({n for n, _, _ in g.KARAKTER}) == 30)
cek("nama file ilustrasi unik", len({g.nama_gambar(n) for n, _, _ in g.KARAKTER}) == 30)
ada = [n for n, _, _ in g.KARAKTER if os.path.exists(os.path.join(g.FOLDER_STATIS, g.nama_gambar(n)))]
cek(f"gambar_kartu: file ada -> alamat, tidak ada -> kosong ({len(ada)}/30 bergambar)",
    all((g.gambar_kartu(n) != "") == (n in ada) for n, _, _ in g.KARAKTER))
print("   tanpa ilustrasi (pakai inisial):", [n for n, _, _ in g.KARAKTER if n not in ada])
cek("ilustrasi kecil (< 80 KB)", all(os.path.getsize(os.path.join(g.FOLDER_STATIS, g.nama_gambar(n))) < 80_000 for n in ada))
cek("kuis: setiap soal 4 pilihan berbeda", all(len(set(p)) == 4 for _, p in g.SOAL_KUIS))
cek("kuis: pertanyaan unik, minimal 30 soal", len({q for q, _ in g.SOAL_KUIS}) == len(g.SOAL_KUIS) >= 30)
baru = ["Prabu Siliwangi", "Arjuna", "Bandung Bondowoso", "Aji Saka", "Putri Mandalika", "Raden Kian Santang",
        "Si Pahit Lidah", "Si Lancang", "Putri Tangguk", "Toba", "Batu Menangis", "Si Kelingking"]
teks_kuis = " ".join(q + " " + " ".join(p) for q, p in g.SOAL_KUIS)
cek("kuis: setiap karakter baru punya soal", all(n in teks_kuis for n in baru))
m = g.MesinGacha(); m.acak = random.Random(7); m.permata = 10 ** 9; dapat = set()
for _ in range(300):
    dapat |= {k["nama"] for k in m.tarik(10)}
cek("semua 30 karakter bisa didapat", len(dapat) == 30)
m = g.MesinGacha(); m.koleksi = {"Prabu Siliwangi": 1}
k = [x for x in m.daftar_koleksi() if x["nama"] == "Prabu Siliwangi"][0]
cek("inisial mengabaikan kurung", g.inisial("Toba (Samosir)") == "T" and g.inisial("Darmi (Batu Menangis)") == "D" and g.inisial("Si Pitung") == "SP")
cek("koleksi mengirim alamat gambar", k["gambar"] == ("img/prabu-siliwangi.webp" if "Prabu Siliwangi" in ada else ""))

# simpan versi lama (tanpa kunci baru) & file rusak
os.makedirs(g.FOLDER_DATA, exist_ok=True)
with open(g.FILE_SIMPAN, "w") as f:
    json.dump({"pemain": "Lama", "permata": 500, "pity": 3, "total_tarik": 3,
               "permata_terpakai": 480, "kode_terpakai": []}, f)
with open(g.FILE_KOLEKSI, "w", encoding="utf-8") as f:
    f.write("nama,rarity,jumlah,level\nGatotkaca,SSR,2,2\nSi Kancil,R,1,1\n")
m = g.MesinGacha(); cek("simpanan versi lama terbaca", m.muat() is None and m.pemain == "Lama")
cek("koleksi versi lama (18 karakter) tetap terbaca", m.koleksi == {"Gatotkaca": 2, "Si Kancil": 1})
if os.path.exists(g.FILE_KOLEKSI):
    os.remove(g.FILE_KOLEKSI)
with open(g.FILE_SIMPAN, "w") as f:
    f.write("{rusak")
m = g.MesinGacha(); pesan = m.muat()
cek("file rusak -> mulai baru + peringatan", pesan and "rusak" in pesan and m.permata == 1600)
for f in os.listdir(g.FOLDER_DATA):
    os.remove(os.path.join(g.FOLDER_DATA, f))

# ---------- 2. API ----------
g.mesin = g.MesinGacha(); g.pesan_muat = None
srv = ThreadingHTTPServer(("127.0.0.1", 0), g.PenanganPermintaan)
threading.Thread(target=srv.serve_forever, daemon=True).start()
DASAR = f"http://127.0.0.1:{srv.server_address[1]}"

def minta(alamat, isi=None, mentah=None):
    data = mentah if mentah is not None else (json.dumps(isi).encode() if isi is not None else None)
    req = urllib.request.Request(DASAR + alamat, data=data, method="POST" if data is not None else "GET")
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())

with urllib.request.urlopen(DASAR + "/") as r:
    cek("halaman utama tersaji", r.status == 200 and b"Legenda Nusantara" in r.read())
daftar_img = ["/" + g.nama_gambar(n) for n in ada]
if os.path.exists(os.path.join(g.FOLDER_STATIS, "img", "kotak.webp")):
    daftar_img.append("/img/kotak.webp")
ok = True
for alamat in daftar_img:
    with urllib.request.urlopen(DASAR + alamat) as r:
        ok = ok and r.status == 200 and r.headers["Content-Type"] == "image/webp" and r.read(4) == b"RIFF"
cek(f"{len(daftar_img)} file gambar tersaji sebagai image/webp", ok)
s, d = minta("/api/state"); cek("GET state", s == 200 and d["state"]["permata"] == 1600)
s, d = minta("/api/tarik", {"kali": 10}); cek("POST tarik 10x", s == 200 and len(d["hasil"]) == 10
                                             and d["state"]["permata"] == 0)
s, d = minta("/api/tarik", {"kali": 1}); cek("tarik saat Permata kurang -> 400", s == 400 and "kurang" in d["error"])
s, d = minta("/api/tarik", {"kali": "abc"}); cek("kali bukan angka -> 400", s == 400)
s, d = minta("/api/tarik", mentah=b"{rusak"); cek("JSON rusak -> 400", s == 400)
s, d = minta("/api/tarik", mentah=b"[1,2]"); cek("JSON bukan objek -> 400", s == 400)
s, d = minta("/api/kode", {"kode": "NUSA2026"}); cek("kode format salah -> 400", s == 400 and "Format" in d["error"])
s, d = minta("/api/kode", {"kode": "nusa-2026-ab12"}); cek("kode benar (huruf kecil) diterima", s == 200 and d["tambah"] == 1600)
s, d = minta("/api/kode", {"kode": "NUSA-2026-AB12"}); cek("kode dipakai ulang -> 400", s == 400 and "sudah" in d["error"])
s, d = minta("/api/nama", {"nama": "1abc"}); cek("nama tidak valid -> 400", s == 400)
s, d = minta("/api/nama", {"nama": "Marchel_21"}); cek("nama valid", s == 200 and d["state"]["pemain"] == "Marchel_21")
s, d = minta("/api/harian", {}); s2, d2 = minta("/api/harian", {})
cek("harian sekali per hari", s == 200 and s2 == 400)
s, d = minta("/api/kuis/soal"); cek("ambil soal", s == 200 and len(d["pilihan"]) == 4)
kunci = g.SOAL_KUIS[d["nomor"]][1][0]
s, d2 = minta("/api/kuis/jawab", {"nomor": d["nomor"], "jawaban": kunci})
cek("jawab benar +80", s == 200 and d2["benar"] and d2["tambah"] == 80)
s, d2 = minta("/api/kuis/jawab", {"nomor": d["nomor"], "jawaban": kunci}); cek("jawab ulang -> 400", s == 400)
s, d = minta("/api/koleksi?urut=nama&filter=SR"); cek("koleksi filter SR (10 kartu)", s == 200 and len(d["kartu"]) == 10)
s, d = minta("/api/riwayat"); cek("riwayat 10 tarikan", s == 200 and d["total"] == 10)
s, d = minta("/api/statistik"); cek("statistik total 10", s == 200 and d["statistik"]["total"] == 10)
s, d = minta("/api/tidakada"); cek("alamat API salah -> 404", s == 404)
cek("file JSON & CSV tersimpan", all(os.path.exists(f) for f in (g.FILE_SIMPAN, g.FILE_KOLEKSI, g.FILE_RIWAYAT)))
# permintaan bersamaan
hasil_par = []
def tarik_par():
    hasil_par.append(minta("/api/tarik", {"kali": 1})[0])
g.mesin.permata = 160 * 5
th = [threading.Thread(target=tarik_par) for _ in range(8)]
[t.start() for t in th]; [t.join() for t in th]
cek("8 permintaan bersamaan: tepat 5 berhasil (kunci thread)", hasil_par.count(200) == 5 and g.mesin.permata == 0)
srv.shutdown()

gagal = [n for n, k in hasil if not k]
print(f"\n{len(hasil) - len(gagal)}/{len(hasil)} lolos")
shutil.rmtree(tmp)
sys.exit(1 if gagal else 0)
