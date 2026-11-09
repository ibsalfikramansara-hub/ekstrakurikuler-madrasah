# Workflow Aplikasi Kegiatan Ekstrakurikuler Madrasah
**Jadwal, Absensi, Materi, dan Capaian**

Dokumen ini adalah rancangan alur kerja (*workflow*) aplikasi untuk mengelola kegiatan ekstrakurikuler madrasah, mencakup jadwal tiap ekskul, absensi setiap sesi kegiatan, pencatatan materi yang diajarkan, dan capaian/perkembangan siswa.

---

## 1. Daftar Role Pengguna

| No | Role | Deskripsi Singkat |
| :--- | :--- | :--- |
| 1 | **Siswa** | Mendaftar ekskul, melihat jadwal, absensi tiap sesi, melihat materi & capaian pribadi. |
| 2 | **Pembina/Pelatih Ekstra** | Mengelola sesi kegiatan: absensi, input materi, dan input capaian/penilaian siswa. |
| 3 | **Koordinator Ekstrakurikuler** | Mengelola data master ekskul, jadwal keseluruhan, persetujuan pendaftaran, *assign* pembina. |
| 4 | **Wali Kelas** | Memantau keikutsertaan & capaian ekskul siswa di kelasnya (bahan rapor). |
| 5 | **Admin/TU** | Mengelola data induk siswa, akun pengguna, dan pengaturan sistem. |
| 6 | **Kepala Madrasah** | Memantau laporan & statistik ekstrakurikuler secara keseluruhan (*read-only*). |
| 7 | **Orang Tua/Wali Santri** *(opsional)* | Melihat jadwal, absensi, dan capaian ekskul anak. |

---

## 2. Alur Login & Pengalihan Halaman

```mermaid
graph TD
    A[Halaman Login] --> B{Autentikasi}
    B -- Gagal --> A
    B -- Berhasil --> C{Cek Role User}
    C -- Siswa --> D[Dashboard Siswa]
    C -- Pembina/Pelatih --> E[Dashboard Pembina]
    C -- Koordinator Ekstrakurikuler --> F[Dashboard Koordinator]
    C -- Wali Kelas --> G[Dashboard Wali Kelas]
    C -- Admin/TU --> H[Dashboard Admin]
    C -- Kepala Madrasah --> I[Dashboard Monitoring]
```

### Ketentuan Login:
- **Siswa** login dengan akun pribadi (NIS/NISN) agar riwayat absensi, materi, dan capaian tercatat individual.
- **Pembina** login untuk membuka sesi kegiatan, hanya bisa mengelola ekskul yang menjadi tanggung jawabnya.
- Sesi pembina aktif mengikuti jadwal ekskul yang diampu, untuk mencegah pembina membuka/mengedit sesi ekskul lain.

---

## 3. Struktur Menu per Role

### 3.1 Siswa
| Menu | Fungsi |
| :--- | :--- |
| **Dashboard** | Ringkasan ekskul yang diikuti, jadwal terdekat, notifikasi |
| **Daftar Ekskul** | Melihat daftar ekskul yang tersedia & mendaftar (sesuai kuota/persetujuan) |
| **Jadwal Kegiatan** | Jadwal seluruh ekskul yang diikuti (hari, jam, lokasi, pembina) |
| **Riwayat Absensi** | Rekap kehadiran per sesi, per ekskul |
| **Materi** | Daftar materi/topik yang sudah diajarkan tiap sesi, termasuk file/dokumen pendukung jika ada |
| **Capaian Saya** | Rekap perkembangan/penilaian, level, atau prestasi yang diraih di tiap ekskul |
| **Profil** | Data pribadi & ekskul yang diikuti |

### 3.2 Pembina/Pelatih Ekstra
| Menu | Fungsi |
| :--- | :--- |
| **Dashboard** | Jadwal sesi hari ini/minggu ini untuk ekskul yang diampu |
| **Buka Sesi Kegiatan** | Mulai sesi, catat tanggal & jam aktual pelaksanaan |
| **Absensi** | Tandai kehadiran siswa per sesi (hadir/izin/sakit/alpa) |
| **Input Materi** | Catat topik/materi yang diajarkan pada sesi tsb., unggah file pendukung jika ada |
| **Input Capaian** | Catat perkembangan/penilaian siswa per sesi atau periodik (skor, level, catatan pembina) |
| **Riwayat Sesi** | Daftar semua sesi yang sudah dilaksanakan beserta rekapnya |
| **Daftar Anggota** | Daftar siswa terdaftar di ekskul yang diampu |

### 3.3 Koordinator Ekstrakurikuler
| Menu | Fungsi |
| :--- | :--- |
| **Dashboard** | Statistik keikutsertaan & kehadiran seluruh ekskul |
| **Manajemen Ekskul** | Tambah/edit jenis ekskul, kuota peserta, deskripsi |
| **Manajemen Jadwal** | Atur jadwal induk seluruh ekskul (hari, jam, lokasi) agar tidak bentrok |
| **Persetujuan Pendaftaran** | Setujui/tolak pendaftaran siswa ke ekskul tertentu (jika kuota terbatas) |
| **Manajemen Pembina** | *Assign* pembina ke ekskul tertentu |
| **Rekap & Laporan** | Filter laporan kehadiran & capaian per ekskul/kelas/periode, export ke Excel/PDF |

### 3.4 Wali Kelas
| Menu | Fungsi |
| :--- | :--- |
| **Dashboard** | Rekap keikutsertaan ekskul siswa di kelasnya |
| **Detail per Siswa** | Riwayat kehadiran, materi yang diikuti, dan capaian di tiap ekskul bahan rapor |
| **Unduh Laporan** | Ekspor laporan ekstrakurikuler per kelas per semester |

### 3.5 Admin/TU
| Menu | Fungsi |
| :--- | :--- |
| **Manajemen Data Siswa** | Data induk siswa & kelas |
| **Manajemen Akun** | Tambah/edit/nonaktifkan akun siswa, pembina, koordinator, wali kelas |
| **Pengaturan Sistem** | Periode semester/tahun ajaran, kategori absensi, kategori capaian |

### 3.6 Kepala Madrasah
| Menu | Fungsi |
| :--- | :--- |
| **Dashboard Monitoring** | Grafik & statistik partisipasi ekstrakurikuler seluruh madrasah (*read-only*) |
| **Laporan** | Unduh laporan ringkas per periode |

### 3.7 Orang Tua/Wali Santri (Opsional)
| Menu/Fitur | Fungsi |
| :--- | :--- |
| **Notifikasi** | Info jadwal kegiatan & ringkasan absensi anak |
| **Capaian Anak** | Ringkasan perkembangan/prestasi anak di ekskul yang diikuti |

---

## 4. Alur Pendaftaran Ekstrakurikuler (Awal Periode)

```mermaid
graph TD
    A[Siswa: Lihat Daftar Ekskul] --> B[Siswa: Daftar Ekskul Pilihan]
    B --> C{Kuota Tersedia?}
    C -- Tidak --> D[Status: Waiting List / Ditolak]
    C -- Ya --> E{Perlu Persetujuan Koordinator?}
    E -- Ya --> F[Koordinator: Review Pendaftaran]
    F -- Ditolak --> D
    F -- Disetujui --> G[Terdaftar Otomatis]
    E -- Tidak --> G
    G --> H[Siswa Resmi Anggota Ekskul]
    H --> I[Masuk ke Jadwal & Absensi Sesi Berjalan]
```

---

## 5. Alur Proses per Sesi Kegiatan (Absensi, Materi, Capaian)

```mermaid
graph TD
    A[Jadwal Sesi Tiba] --> B[Pembina: Buka Sesi Kegiatan]
    B --> C[Pembina: Lakukan Absensi Siswa]
    C --> D[Pembina: Input Materi yang Diajarkan]
    D --> E{Ada Penilaian/Capaian Hari Ini?}
    E -- Ya --> F[Pembina: Input Capaian per Siswa]
    E -- Tidak --> G[Sesi Ditutup]
    F --> G
    G --> H[Data Tersimpan: Absensi + Materi + Capaian]
    H --> I[Siswa/Orang Tua Bisa Lihat Rekap]
    H --> J[Rekap Otomatis Terakumulasi ke Laporan Periodik]
```

---

## 6. State Diagram Sesi Kegiatan

```mermaid
stateDiagram-v2
    [*] --> Terjadwal
    Terjadwal --> SesiDibuka : Pembina buka sesi
    SesiDibuka --> AbsensiTercatat : Absensi selesai
    AbsensiTercatat --> MateriTercatat : Materi diinput
    MateriTercatat --> CapaianTercatat : Capaian diinput (opsional)
    MateriTercatat --> SesiSelesai : Tanpa capaian
    CapaianTercatat --> SesiSelesai
    SesiSelesai --> [*]
```

---

## 7. Pertimbangan Keamanan & Validasi

- **Role-Based Access Control (RBAC):** Pembina hanya bisa mengelola sesi ekskul yang diampunya; wali kelas hanya melihat siswa di kelasnya.
- **Audit Trail:** Setiap absensi, materi, dan capaian tercatat siapa yang menginput dan kapan, tidak bisa dihapus sembarangan (hanya diedit dengan log perubahan).
- **Validasi Jadwal Bentrok:** Sistem memperingatkan koordinator jika jadwal dua ekskul bentrok pada hari/jam/lokasi yang sama.
- **Validasi Kuota Pendaftaran:** Sistem otomatis menutup pendaftaran begitu kuota ekskul tercapai, dengan opsi *waiting list*.
- **Konsistensi Data Capaian:** Kategori/skala penilaian capaian diatur terpusat oleh admin/koordinator agar seragam antar-pembina.
- **Backup & Histori Semester:** Data absensi, materi, dan capaian per semester diarsipkan agar bisa diakses untuk rapor tahun-tahun berikutnya.

---

## 8. Usulan Fitur Tambahan (Ide)

- **Sertifikat Digital Otomatis:** Dihasilkan sistem di akhir semester/tahun berdasarkan rekap kehadiran & capaian, bisa diunduh siswa/orang tua.
- **Leaderboard/Prestasi Ekskul:** Menampilkan siswa berprestasi (misal juara lomba) untuk motivasi & apresiasi.
- **Progress Bar Level/Tingkatan:** Khususnya untuk ekskul berjenjang (mis. Pramuka: Ramu-Rakit-Terap, atau seni bela diri dengan tingkatan sabuk).
- **Galeri Dokumentasi Sesi:** Pembina bisa unggah foto kegiatan tiap sesi sebagai portofolio ekskul.
- **Notifikasi Otomatis:** Mengirim pengingat ke siswa/orang tua H-1 sebelum jadwal kegiatan, serta notifikasi jika siswa alpa berturut-turut.
- **Integrasi ke Rapor P5/Profil Pelajar:** Rekap capaian ekstrakurikuler bisa diekspor/terhubung ke sistem penilaian rapor madrasah.
- **Presensi dengan QR/Barcode (Opsional):** Seperti pola presensi bahasa pagi jika ingin proses absensi lebih cepat untuk ekskul dengan peserta banyak.
- **Evaluasi Pembina oleh Koordinator:** Form umpan balik ringkas per semester untuk kualitas pengelolaan ekskul.
- **Riwayat Lintas Tahun Ajaran:** Siswa bisa melihat jejak ekskul yang pernah diikuti dari kelas awal hingga saat ini, berguna untuk portofolio kelulusan.

---

## 9. Ringkasan Halaman Aplikasi (Page List)

1. Halaman Login
2. Dashboard (berbeda tampilan per role)
3. Daftar & Pendaftaran Ekskul (Siswa)
4. Jadwal Kegiatan (semua role, filter berbeda)
5. Halaman Buka Sesi & Absensi (Pembina)
6. Halaman Input Materi (Pembina)
7. Halaman Input Capaian/Penilaian (Pembina)
8. Riwayat Absensi & Materi (Siswa, Wali Kelas)
9. Halaman Capaian/Portofolio Siswa (Siswa, Wali Kelas, Orang Tua)
10. Manajemen Ekskul & Jadwal Induk (Koordinator)
11. Persetujuan Pendaftaran (Koordinator)
12. Manajemen Data Siswa & Akun (Admin)
13. Laporan & Rekap Ekspor (Koordinator, Wali Kelas, Kepala Madrasah)
14. Halaman Profil (semua role)

> **Catatan:** Dokumen ini bisa menjadi acuan awal untuk desain database (tabel: `siswa`, `ekskul`, `pendaftaran`, `jadwal`, `sesi`, `absensi`, `materi`, `capaian`, `pembina`) dan wireframe UI aplikasi.