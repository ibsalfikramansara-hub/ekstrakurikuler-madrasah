# 🎓 Sistem Manajemen Kegiatan Ekstrakurikuler Madrasah

Sistem informasi manajemen kegiatan ekstrakurikuler madrasah modern dengan **Role-Based Access Control (RBAC)**, antarmuka responsif mobile-first dengan efek 3D timbul (*tactile elevation*), dan dukungan **One-Click Deployment ke Vercel & GitHub (100% Gratis Tanpa Kartu Kredit)**.

---

## 📋 Fitur Utama Sistem

- **7 Role Pengguna Terintegrasi:** Siswa, Pembina / Pelatih, Koordinator Ekstrakurikuler, Wali Kelas, Admin / TU, Kepala Madrasah, Orang Tua / Wali Murid.
- **Kartu Timbul Berdimensi (3D Tactile Design):** Desain visual interaktif dengan bayangan bertingkat dan efek liftoff saat disorot / diklik.
- **Pendaftaran & Kuota Ekskul:** Pengajuan pendaftaran siswa dengan validasi kuota otomatis dan persetujuan koordinator.
- **Sesi & Presensi Digital:** Buka sesi latihan, presensi kehadiran (hadir, sakit, izin, alpa), unggah materi, dan penilaian capaian rapor.
- **Ekspor Laporan Excel:** Unduh laporan rekapitulasi data anggota, sesi, dan capaian siswa dalam format `.xlsx`.
- **Manajemen Akun Terpadu:** Tambah akun baru untuk semua role dan fitur reset kata sandi langsung dari dashboard admin.
- **Audit Trail & Keamanan:** Pencatatan otomatis setiap aktivitas pengguna dan proteksi CSRF.

---

## 🛠️ Tech Stack & Arsitektur

- **Backend:** Python 3.9+ / 3.11+, Flask 3.0, SQLAlchemy ORM, Flask-Login, Flask-WTF (CSRF), Flask-CORS.
- **Frontend:** HTML5, Tailwind CSS, FontAwesome 6, Google Fonts Plus Jakarta Sans / Poppins.
- **Database:**
  - *Lokal / Vercel Serverless:* SQLite otomatis (`/tmp/ekskul.db` di Vercel, `ekskul.db` di lokal).
  - *Cloud Production:* PostgreSQL (kompatibel penuh dengan Neon.tech, Supabase, Railway, atau Render).
- **Serverless Runtime:** Vercel Python Serverless Function (`api/index.py` & `vercel.json`).

---

## ⚡ Skrip Otomatisasi Windows (1-Klik Tanpa Ketik Terminal)

Proyek ini telah dilengkapi 3 skrip batch interaktif di folder utama:

| File Script | Fungsi Utama |
|---|---|
| **`upload_ke_github.bat`** | **1-Klik Deploy ke GitHub & Vercel**: otomatis `git add`, `commit` dengan timestamp, dan `push` ke branch `main`. Vercel otomatis update dalam 15-30 detik. |
| **`deploy.bat`** | **Pusat Kendali Interaktif**: menu untuk menjalankan server lokal, menjalankan unit test suite, backup/restore data JSON, dan tunneling. |
| **`online_tunnel.bat`** | **Online Instan via Cloudflare**: membuat URL HTTPS publik gratis (`*.trycloudflare.com`) langsung dari localhost dalam hitungan detik tanpa registrasi. |

---

## 🚀 Panduan Deployment ke Vercel (100% Gratis Selamanya)

Aplikasi ini sudah dikonfigurasi siap tayang (*production-ready*) di Vercel:

### Langkah 1: Unggah ke GitHub
1. Klik dua kali file **`upload_ke_github.bat`**.
2. Masukkan URL repositori GitHub Anda jika baru pertama kali.
3. Hanya kode yang terunggah ke branch `main`; data pengguna tidak pernah ikut.

### Langkah 2: Hubungkan Repositori ke Vercel
1. Buka [https://vercel.com](https://vercel.com) dan login menggunakan akun GitHub Anda.
2. Klik tombol **"Add New..."** &rarr; **"Project"**.
3. Pilih repositori GitHub proyek ini, lalu klik **"Deploy"**.
4. Vercel akan otomatis membaca file `vercel.json` dan menyajikan aplikasi Anda secara online di alamat:
   ```text
   https://nama-proyek-anda.vercel.app
   ```
5. Pasang database PostgreSQL gratis (Vercel → **Storage** → **Neon**) sehingga `DATABASE_URL` terisi otomatis. Tanpa ini data hilang sewaktu-waktu.
6. Tambahkan Environment Variable berikut di Vercel, lalu deploy ulang:

| Nama | Isi |
|---|---|
| `ADMIN_PASSWORD` | Sandi akun `admin` pertama (min. 8 karakter) |
| `SECRET_KEY` | String acak panjang |

Produksi **tidak** dibuatkan akun demo, dan sandi demo ditolak saat login. Cek `/api/health`: `persisten` dan `admin_siap` harus `true`.

---

## 💻 Cara Menjalankan di Komputer Lokal

1. Klik dua kali file **`deploy.bat`**.
2. Pilih menu **`[1] Jalankan Server Lokal`**.
3. Browser akan otomatis terbuka ke alamat **`http://localhost:5000`**.

---

## 🧪 Menjalankan Automated Unit Test Suite

Untuk memastikan seluruh alur sistem (autentikasi, perizinan role, workflow ekskul, null-safety) berfungsi sempurna:
```bash
python -m unittest discover -s tests -t . -v
```
Atau cukup buka **`deploy.bat`** lalu pilih menu **`[2]`**.

---

## 🔑 Akun Demo (hanya komputer lokal)

> Jangan membuka server lokal berisi akun demo ke internet (mis. lewat `online_tunnel.bat`) tanpa mengganti sandinya.

| Peran (Role) | Username | Kata Sandi | Keterangan |
|---|---|---|---|
| **Admin / TU** | `admin` | `admin123` | Manajemen pengguna, data siswa, pengaturan sistem, audit trail |
| **Siswa** | `siswa` | `siswa123` | Pendaftaran ekskul, jadwal kegiatan, materi, rapor capaian |
| **Pembina Pramuka** | `pembina` | `pembina123` | Buka sesi latihan, input presensi, unggah modul |
| **Koordinator** | `koordinator` | `koor123` | Manajemen ekskul & jadwal induk, persetujuan pendaftar |
| **Wali Kelas** | `wali` | `wali123` | Monitoring partisipasi santri kelas, ekspor Excel |
| **Kepala Madrasah** | `kepala` | `kepala123` | Grafik analitik, pemantauan kegiatan, laporan eksekutif |
| **Orang Tua** | `ortu` | `ortu123` | Pemantauan presensi dan riwayat kegiatan ananda |
