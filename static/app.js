// Gacha Legenda Nusantara (Web) - logika tampilan di browser.
// Semua perhitungan gacha dilakukan oleh server Python; file ini hanya menampilkan hasil.
"use strict";

const $ = (id) => document.getElementById(id);
const BINTANG = { SSR: "★★★★★", SR: "★★★★", R: "★★★" };
let state = null;
let urut = "rarity";
let saring = "Semua";
let soal = null;
let pengatur = [];          // timer animasi kotak pusaka, dibatalkan oleh tombol Lewati
let hasilTertunda = null;   // hasil tarikan yang menunggu animasi selesai
const PERINGKAT = { R: 0, SR: 1, SSR: 2 };

// ---------- komunikasi dengan server ----------
async function api(alamat, isi) {
  const opsi = isi === undefined ? {} : {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(isi),
  };
  try {
    const respons = await fetch(alamat, opsi);
    const data = await respons.json();
    if (data.state) perbaruiHeader(data.state);
    if (!respons.ok) { tampilkanToast(data.error || "Terjadi kesalahan.", "error"); return null; }
    return data;
  } catch (e) {
    tampilkanToast("Server tidak terhubung. Pastikan server.py masih berjalan.", "error");
    return null;
  }
}

function rupiahAngka(n) { return Number(n).toLocaleString("id-ID"); }

function tampilkanToast(pesan, jenis = "") {
  const t = $("toast");
  t.textContent = pesan;
  t.className = "toast tampil " + jenis;
  clearTimeout(t.timer);
  t.timer = setTimeout(() => (t.className = "toast " + jenis), 2600);
}

function tampilkanTambah(jumlah) {
  if (!jumlah) return;
  const el = document.createElement("span");
  el.className = "melayang";
  el.textContent = "+" + rupiahAngka(jumlah);
  $("kotakPermata").appendChild(el);
  setTimeout(() => el.remove(), 1300);
}

// ---------- header ----------
function perbaruiHeader(s) {
  state = s;
  $("jumlahPermata").textContent = rupiahAngka(s.permata);
  $("perMenit").textContent = "+" + rupiahAngka(s.per_menit) + " / menit";
  $("namaPemain").textContent = s.pemain;
  $("sisaPity").textContent = s.sisa_pity;
  $("pityIsi").style.width = (s.pity / (s.pity + s.sisa_pity)) * 100 + "%";
  $("tarik1").disabled = s.permata < s.harga_1x;
  $("tarik10").disabled = s.permata < s.harga_10x;
  $("tombolHarian").disabled = !s.harian_siap;
  $("tombolHarian").textContent = s.harian_siap ? "Klaim +480" : "Sudah diklaim hari ini";
  $("sisaKuis").textContent = s.sisa_kuis + "/" + s.batas_kuis + " soal";
  $("jumlahKoleksi").textContent = s.jumlah_kartu + "/" + s.total_karakter;
  tampilkanTambah(s.tambah);
}

// ---------- kartu ----------
function seniKartu(k, terkunci) {
  // ilustrasi tokoh; bila file gambar tidak ada, inisial tetap tampil di belakangnya
  const huruf = terkunci ? "?" : k.inisial;
  const gambar = k.gambar
    ? `<img class="gambar${terkunci ? " siluet" : ""}" src="${k.gambar}" alt="" loading="lazy" onerror="this.remove()">` : "";
  const tanya = terkunci && k.gambar ? `<span class="tanya">?</span>` : "";
  return `<div class="seni"><div class="wajah">${huruf}</div>${gambar}${tanya}</div>`;
}

function buatKartu(k, mode) {
  const el = document.createElement("div");
  const terkunci = mode === "koleksi" && k.jumlah === 0;
  el.className = "kartu " + k.rarity + (terkunci ? " terkunci" : "");
  let lencana = "";
  if (mode === "hasil") {
    if (k.tukar) lencana = `<span class="lencana tukar">+${k.tukar}</span>`;
    else if (k.baru) lencana = `<span class="lencana baru">BARU</span>`;
    else lencana = `<span class="lencana">Lv ${k.level}</span>`;
  } else if (!terkunci) {
    lencana = `<span class="lencana">Lv ${k.level}</span>`;
  }
  const bawah = mode === "koleksi" && !terkunci
    ? `<div class="yield">+${k.hasil} / ${k.detik} dtk</div>` : `<div class="bintang">${BINTANG[k.rarity]}</div>`;
  el.innerHTML = `${seniKartu(k, terkunci)}
    <span class="rarity">${k.rarity}</span>${lencana}
    <div class="keterangan"><div class="nama">${terkunci ? "???" : k.nama}</div>
    <div class="julukan">${terkunci ? "Belum dimiliki" : k.julukan}</div>${bawah}</div>`;
  return el;
}

// ---------- animasi kotak pusaka ----------
function hentikanAnimasi() {
  pengatur.forEach(clearTimeout);
  pengatur = [];
}

function jadwal(fungsi, ms) { pengatur.push(setTimeout(fungsi, ms)); }

function animasiKotak(hasil, kali) {
  // sinar kotak memberi petunjuk rarity tertinggi: biru (R), ungu (SR), emas (SSR)
  const tertinggi = hasil.reduce((a, k) => (PERINGKAT[k.rarity] > PERINGKAT[a] ? k.rarity : a), "R");
  const lapisan = $("lapisanKotak");
  hasilTertunda = { hasil, kali };
  lapisan.className = "lapisan lapisan-kotak sinar-R";
  lapisan.hidden = false;
  $("kotakPusaka").className = "kotak-pusaka goyang";
  if (PERINGKAT[tertinggi] >= 1) jadwal(() => lapisan.classList.replace("sinar-R", "sinar-SR"), 800);
  if (tertinggi === "SSR") jadwal(() => lapisan.classList.replace("sinar-SR", "sinar-SSR"), 1400);
  jadwal(() => $("kotakPusaka").classList.add("terbuka"), tertinggi === "SSR" ? 2000 : 1600);
  if (tertinggi === "SSR") {
    jadwal(() => lapisan.classList.add("kilat"), 2150);       // kilat putih khusus SSR
    jadwal(() => tampilkanHasil(false), 2600);
  } else {
    jadwal(() => tampilkanHasil(false), 2000);
  }
}

function tampilkanHasil(langsungBuka) {
  hentikanAnimasi();
  $("lapisanKotak").hidden = true;
  if (!hasilTertunda) return;
  const { hasil, kali } = hasilTertunda;
  hasilTertunda = null;
  const grid = $("gridHasil");
  grid.innerHTML = "";
  grid.className = "grid-hasil" + (kali === 1 ? " tunggal" : "");
  const adaSSR = hasil.some((k) => k.rarity === "SSR");
  $("judulHasil").textContent = adaSSR ? "Legenda SSR Muncul!" : "Hasil Tarik " + kali + "x";
  $("judulHasil").className = "hasil-judul" + (adaSSR ? " ssr" : "");
  $("bukaSemua").hidden = kali === 1;
  hasil.forEach((k, i) => {
    const wadah = document.createElement("div");
    wadah.className = "balik" + (k.rarity === "SSR" ? " ssr-cahaya" : "") + (langsungBuka ? " buka instan" : "");
    const dalam = document.createElement("div");
    dalam.className = "balik-dalam";
    dalam.innerHTML = `<div class="punggung"><span>GLN</span></div>`;
    dalam.appendChild(buatKartu(k, "hasil"));
    wadah.appendChild(dalam);
    wadah.onclick = () => wadah.classList.add("buka");
    grid.appendChild(wadah);
    if (!langsungBuka) setTimeout(() => wadah.classList.add("buka"), 350 + i * 220);
  });
  $("lapisanHasil").hidden = false;
}

// ---------- tarik ----------
async function tarik(kali) {
  $("tarik1").disabled = $("tarik10").disabled = true;
  const data = await api("/api/tarik", { kali });
  if (!data) { perbaruiHeader(state); return; }
  animasiKotak(data.hasil, kali);
}

// ---------- koleksi ----------
async function muatKoleksi() {
  const data = await api(`/api/koleksi?urut=${urut}&filter=${saring}`);
  if (!data) return;
  const grid = $("gridKoleksi");
  grid.innerHTML = "";
  data.kartu.forEach((k) => grid.appendChild(buatKartu(k, "koleksi")));
}

// ---------- kuis ----------
async function muatSoal() {
  $("soalBerikut").hidden = true;
  $("umpan").textContent = "";
  $("umpan").className = "umpan";
  const data = await api("/api/kuis/soal");
  const wadah = $("pilihan");
  wadah.innerHTML = "";
  if (!data) {
    soal = null;
    $("pertanyaan").textContent = "Kuis hari ini sudah selesai. Kembali lagi besok!";
    return;
  }
  soal = data;
  $("pertanyaan").textContent = data.pertanyaan;
  data.pilihan.forEach((teks, i) => {
    const b = document.createElement("button");
    b.innerHTML = `<span class="huruf">${"ABCD"[i]}</span><span>${teks}</span>`;
    b.onclick = () => jawab(teks, b);
    wadah.appendChild(b);
  });
}

async function jawab(teks, tombol) {
  const semua = [...$("pilihan").children];
  semua.forEach((b) => (b.disabled = true));
  const data = await api("/api/kuis/jawab", { nomor: soal.nomor, jawaban: teks });
  if (!data) return;
  semua.forEach((b) => { if (b.lastChild.textContent === data.kunci) b.classList.add("benar"); });
  const umpan = $("umpan");
  if (data.benar) {
    umpan.textContent = "Benar! +80 Permata";
    umpan.className = "umpan benar";
  } else {
    tombol.classList.add("salah");
    umpan.textContent = "Kurang tepat. Jawaban yang benar: " + data.kunci;
    umpan.className = "umpan salah";
  }
  if (data.state.sisa_kuis > 0) {
    $("soalBerikut").hidden = false;
  } else {
    umpan.textContent += " | Kuis hari ini selesai.";
  }
}

// ---------- riwayat ----------
async function muatRiwayat() {
  const data = await api("/api/riwayat");
  if (!data) return;
  const wadah = $("daftarRiwayat");
  $("totalRiwayat").textContent = data.total + " tarikan";
  wadah.innerHTML = data.riwayat.length ? "" : `<div class="kosong">Belum ada tarikan.</div>`;
  data.riwayat.forEach(([waktu, nama, rarity]) => {
    const inisial = nama.split("(")[0].trim().split(" ").slice(0, 2).map((k) => k[0]).join("").toUpperCase();
    const slug = nama.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
    const baris = document.createElement("div");
    baris.className = "baris-riwayat";
    baris.innerHTML = `<div class="mini ${rarity}">${inisial}<img src="img/${slug}.webp" alt="" loading="lazy" onerror="this.remove()"></div>
      <div class="isi"><b>${nama}</b><span>${waktu}</span></div><span class="label-r ${rarity}">${rarity}</span>`;
    wadah.appendChild(baris);
  });
}

// ---------- statistik ----------
async function muatStatistik() {
  const data = await api("/api/statistik");
  if (!data) return;
  const st = data.statistik;
  $("kotakAngka").innerHTML = [
    [st.total, "Total tarikan"], [rupiahAngka(st.terpakai), "Permata terpakai"],
    [st.hitung.SSR, "Kartu SSR"], [state.jumlah_kartu + "/" + state.total_karakter, "Karakter dimiliki"],
  ].map(([n, t]) => `<div class="angka"><b>${n}</b><span>${t}</span></div>`).join("");
  const warna = { SSR: "var(--ssr)", SR: "var(--sr)", R: "var(--r)" };
  $("barRarity").innerHTML = ["SSR", "SR", "R"].map((r) => `
    <div class="bar-baris"><div class="bar-label"><span class="label-r ${r}">${r} &middot; ${st.hitung[r]} kartu</span>
    <span>${st.persen[r]}% <span class="redup">(resmi ${st.peluang[r]}%)</span></span></div>
    <div class="bar"><div style="width:${st.persen[r]}%;background:${warna[r]}"></div></div></div>`).join("");
  const nama = { pasif: "Penghasilan kartu", harian: "Hadiah harian", kuis: "Kuis legenda",
    duplikat: `Tukar duplikat (${st.jumlah_tukar} kartu)`, kode: "Kode hadiah" };
  $("asalPermata").innerHTML = Object.keys(nama).map((k) =>
    `<div class="sumber-baris"><span>${nama[k]}</span><b>+${rupiahAngka(st.sumber[k])}</b></div>`).join("");
}

// ---------- navigasi ----------
function bukaTampilan(nama) {
  document.querySelectorAll("#menu button").forEach((b) => b.classList.toggle("aktif", b.dataset.v === nama));
  document.querySelectorAll(".tampilan").forEach((v) => v.classList.toggle("aktif", v.id === "v-" + nama));
  if (nama === "koleksi") muatKoleksi();
  if (nama === "kuis" && !soal) muatSoal();
  if (nama === "riwayat") muatRiwayat();
  if (nama === "statistik") muatStatistik();
  window.scrollTo(0, 0);
}

document.querySelectorAll("#menu button").forEach((b) => (b.onclick = () => bukaTampilan(b.dataset.v)));
document.querySelectorAll("#pilihUrut button").forEach((b) => (b.onclick = () => {
  urut = b.dataset.u;
  document.querySelectorAll("#pilihUrut button").forEach((x) => x.classList.toggle("aktif", x === b));
  muatKoleksi();
}));
document.querySelectorAll("#pilihFilter button").forEach((b) => (b.onclick = () => {
  saring = b.dataset.f;
  document.querySelectorAll("#pilihFilter button").forEach((x) => x.classList.toggle("aktif", x === b));
  muatKoleksi();
}));

$("tarik1").onclick = () => tarik(1);
$("tarik10").onclick = () => tarik(10);
$("lewati").onclick = () => tampilkanHasil(true);
$("bukaSemua").onclick = () => document.querySelectorAll("#gridHasil .balik").forEach((b) => b.classList.add("buka"));
$("tutupHasil").onclick = () => { $("lapisanHasil").hidden = true; };
$("soalBerikut").onclick = muatSoal;

$("tombolHarian").onclick = async () => {
  const data = await api("/api/harian", {});
  if (data) tampilkanToast("Hadiah harian diklaim: +" + data.tambah + " Permata", "sukses");
};
$("tombolKode").onclick = async () => {
  const data = await api("/api/kode", { kode: $("inputKode").value });
  if (data) { tampilkanToast("Kode berhasil: +" + rupiahAngka(data.tambah) + " Permata", "sukses"); $("inputKode").value = ""; }
};
$("tombolNama").onclick = () => { $("inputNama").value = state ? state.pemain : ""; $("lapisanNama").hidden = false; };
$("batalNama").onclick = () => { $("lapisanNama").hidden = true; };
$("simpanNama").onclick = async () => {
  const data = await api("/api/nama", { nama: $("inputNama").value });
  if (data) { $("lapisanNama").hidden = true; tampilkanToast("Nama diganti menjadi " + data.pemain, "sukses"); }
};

// ---------- mulai ----------
(async function mulai() {
  const data = await api("/api/state");
  if (data && data.peringatan) tampilkanToast(data.peringatan, "error");
  setInterval(() => api("/api/state"), 5000);   // detak penghasilan pasif selama halaman dibuka
})();
