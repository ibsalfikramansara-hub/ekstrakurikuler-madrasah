"""
Tes keamanan, hak akses per peran, alur inti, dan kebocoran berkas.
Selalu memakai database in-memory.
"""

import io
import os
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.app import create_app
from backend.bootstrap import init_database
from backend.config import get_secret_key, get_database_uri
from backend.extensions import db
from backend.models import (User, Student, Kelas, Parent, Extracurricular, Registration,
                            Schedule, Session, Material, Achievement, AuditLog, Attendance)
from backend.seed import seed_initial_data

AKUN = {"admin": ("admin", "admin123"), "kepala": ("kepala", "kepala123"),
        "koordinator": ("koordinator", "koor123"), "wali": ("wali", "wali123"),
        "orangtua": ("ortu", "ortu123"), "siswa": ("siswa", "siswa123"),
        "pembina": ("pembina", "pembina123")}

HALAMAN = {
    "admin": ["/admin/dashboard", "/admin/siswa", "/admin/siswa/tambah", "/admin/siswa/1/edit",
              "/admin/akun", "/admin/pengaturan", "/admin/audit"],
    "kepala": ["/kepala/dashboard", "/kepala/laporan", "/kepala/laporan?format=excel"],
    "koordinator": ["/koordinator/dashboard", "/koordinator/ekskul", "/koordinator/ekskul/tambah",
                    "/koordinator/ekskul/1/edit", "/koordinator/jadwal", "/koordinator/jadwal/tambah",
                    "/koordinator/persetujuan", "/koordinator/pembina", "/koordinator/laporan",
                    "/koordinator/laporan?format=excel"],
    "pembina": ["/pembina/dashboard", "/pembina/sesi/buka", "/pembina/ekskul/1/anggota",
                "/pembina/ekskul/1/sesi"],
    "wali": ["/wali/dashboard", "/wali/daftar-siswa", "/wali/siswa/1", "/wali/unduh-laporan",
             "/wali/unduh-laporan?format=excel"],
    "siswa": ["/siswa/dashboard", "/siswa/ekskul", "/siswa/jadwal", "/siswa/absensi",
              "/siswa/materi", "/siswa/capaian", "/siswa/profil"],
    "orangtua": ["/orangtua/dashboard", "/orangtua/anak/1"],
}


class Dasar(unittest.TestCase):
    def setUp(self):
        self.app = create_app("testing")
        self.ctx = self.app.app_context()
        self.ctx.push()
        db.create_all()
        seed_initial_data(db)

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.ctx.pop()

    def masuk(self, role, username=None, password=None):
        c = self.app.test_client()
        u, p = AKUN.get(role, (None, None))
        res = c.post("/login", data={"username": username or u, "password": password or p, "role": role})
        self.assertEqual(res.status_code, 302, f"login {role} gagal")
        return c


class HakAkses(Dasar):
    def test_setiap_peran_membuka_semua_menunya(self):
        for role, urls in HALAMAN.items():
            c = self.masuk(role)
            for url in urls:
                self.assertEqual(c.get(url).status_code, 200, f"{role} {url}")

    def test_peran_lain_dan_tamu_ditolak(self):
        for role in AKUN:
            c = self.masuk(role)
            for pemilik, urls in HALAMAN.items():
                if pemilik != role:
                    res = c.get(urls[0])
                    self.assertEqual(res.status_code, 302, f"{role} -> {urls[0]}")
        tamu = self.app.test_client()
        for urls in HALAMAN.values():
            for url in urls:
                self.assertEqual(tamu.get(url).status_code, 302, url)
        self.assertEqual(tamu.get("/check-session").status_code, 401)
        self.assertEqual(tamu.get("/uploads/apa-saja.txt").status_code, 302)

    def test_register_tidak_bisa_membuat_peran_staf(self):
        for role in ("admin", "kepala", "koordinator", "pembina", "wali"):
            res = self.app.test_client().post("/register", data={
                "username": "x_" + role, "password": "sandi-panjang-1", "name": "X", "role": role})
            self.assertEqual(res.status_code, 400)
            self.assertIsNone(User.query.filter_by(username="x_" + role).first())

    def test_username_berbahaya_ditolak(self):
        res = self.app.test_client().post("/register", data={
            "username": "a');alert(1)//", "password": "sandi-panjang-1", "name": "X",
            "role": "siswa", "nis": "999"})
        self.assertEqual(res.status_code, 400)

    def test_ganti_sandi_dan_nonaktif_mengakhiri_sesi(self):
        siswa = self.masuk("siswa")
        admin = self.masuk("admin")
        uid = User.query.filter_by(username="siswa").first().id
        admin.post(f"/admin/akun/{uid}/reset-password", data={"new_password": "sandi-baru-123"})
        self.assertEqual(siswa.get("/siswa/dashboard").status_code, 302)
        baru = self.masuk("siswa", password="sandi-baru-123")
        admin.post(f"/admin/akun/{uid}/nonaktifkan")
        self.assertEqual(baru.get("/siswa/dashboard").status_code, 302)

    def test_pembatasan_tebak_sandi(self):
        c = self.app.test_client()
        data = {"username": "admin", "password": "salah", "role": "admin"}
        for _ in range(5):
            self.assertEqual(c.post("/login", data=data).status_code, 401)
        self.assertEqual(c.post("/login", data={**data, "password": "admin123"}).status_code, 429)

    def test_login_siswa_dengan_nis(self):
        self.masuk("siswa", username="12345")

    def test_audit_aktif(self):
        self.masuk("admin")
        self.assertTrue(AuditLog.query.filter_by(action="login").first())

    def test_csrf_aktif_di_luar_tes(self):
        self.app.config["WTF_CSRF_ENABLED"] = True
        res = self.app.test_client().post("/login", data={"username": "admin"})
        self.assertEqual(res.status_code, 400)


class AlurInti(Dasar):
    def test_kuota_daftar_tunggu_dan_daftar_ulang(self):
        pmr = Extracurricular.query.filter_by(name="PMR").first()
        pmr.quota = 1
        db.session.commit()
        admin = self.masuk("admin")
        for n in (2, 3):
            admin.post("/admin/akun/tambah", data={"username": f"s{n}0", "password": "sandi-panjang-1",
                                                   "role": "siswa", "nis": f"500{n}", "nama_lengkap": f"S{n}"})
        a = self.masuk("siswa", "s20", "sandi-panjang-1")
        b = self.masuk("siswa", "s30", "sandi-panjang-1")
        self.assertEqual(a.post(f"/siswa/ekskul/{pmr.id}/daftar").get_json()["status"], "approved")
        self.assertEqual(b.post(f"/siswa/ekskul/{pmr.id}/daftar").get_json()["status"], "waiting_list")
        koor = self.masuk("koordinator")
        reg = Registration.query.filter_by(status="waiting_list").first()
        koor.post(f"/koordinator/persetujuan/{reg.id}/setujui")
        db.session.refresh(reg)
        self.assertEqual(reg.status, "waiting_list", "kuota tidak boleh terlampaui")
        koor.post(f"/koordinator/persetujuan/{reg.id}/tolak")
        pmr.quota = 5
        db.session.commit()
        self.assertEqual(b.post(f"/siswa/ekskul/{pmr.id}/daftar").get_json()["status"], "approved")

    def test_sesi_absensi_materi_capaian_rekap(self):
        p = self.masuk("pembina")
        p.post("/pembina/sesi/buka", data={"ekskul_id": 1, "tanggal": "2026-11-16", "schedule_id": 2})
        self.assertEqual(Session.query.count(), 0, "jadwal ekskul lain ditolak")
        p.post("/pembina/sesi/buka", data={"ekskul_id": 1, "tanggal": "2026-11-16", "schedule_id": 1})
        sid = Session.query.first().id
        p.post(f"/pembina/sesi/{sid}/absensi", data={"status_1": "hadir"})
        self.assertEqual(Attendance.query.count(), 1)
        p.post(f"/pembina/sesi/{sid}/materi", data={"title": "Tali", "file": (io.BytesIO(b"isi"), "modul.txt")},
               content_type="multipart/form-data")
        path = Material.query.first().file_path
        for buruk in ("9999", "-1", "abc", "nan"):
            self.assertEqual(p.post(f"/pembina/sesi/{sid}/capaian", data={"score_1": buruk}).status_code, 302)
        self.assertEqual(Achievement.query.count(), 0)
        p.post(f"/pembina/sesi/{sid}/capaian", data={"score_1": "88", "level_1": "A"})
        self.assertEqual(Achievement.query.first().score, 88)
        p.post(f"/pembina/sesi/{sid}/tutup")
        self.assertIn(b"Tali", p.get(f"/pembina/sesi/{sid}/rekap").data)
        for role in ("siswa", "orangtua", "wali", "koordinator", "kepala", "pembina"):
            res = self.masuk(role).get(f"/uploads/{path}")
            self.assertEqual((res.status_code, res.data), (200, b"isi"), role)
        self.assertEqual(self.masuk("pembina", "pembina_pmr", "pembina123").get(f"/uploads/{path}").status_code, 403)
        self.assertEqual(self.masuk("admin").get(f"/uploads/{path}").status_code, 403)
        lain = self.masuk("pembina", "pembina_pmr", "pembina123")
        self.assertEqual(lain.get(f"/pembina/sesi/{sid}/rekap").status_code, 302)

    def test_jadwal_bentrok_hanya_bila_jam_beririsan(self):
        k = self.masuk("koordinator")
        dasar = {"ekskul_id": 2, "day_of_week": "Sabtu", "location": "Aula"}
        k.post("/koordinator/jadwal/tambah", data={**dasar, "start_time": "08:00", "end_time": "10:00"})
        k.post("/koordinator/jadwal/tambah", data={**dasar, "ekskul_id": 3, "start_time": "09:00", "end_time": "11:00"})
        k.post("/koordinator/jadwal/tambah", data={**dasar, "ekskul_id": 3, "start_time": "13:00", "end_time": "12:00"})
        k.post("/koordinator/jadwal/tambah", data={**dasar, "ekskul_id": 3, "start_time": "10:00", "end_time": "11:00"})
        self.assertEqual(Schedule.query.filter_by(location="Aula").count(), 2)
        j = Schedule.query.filter_by(location="Aula").first()
        k.post(f"/koordinator/jadwal/{j.id}/hapus")
        self.assertEqual(Schedule.query.filter_by(location="Aula").count(), 1)

    def test_jadwal_tampil_di_dashboard_siswa(self):
        self.assertIn(b"Lapangan Utama", self.masuk("siswa").get("/siswa/dashboard").data)

    def test_input_salah_tidak_membuat_server_error(self):
        k = self.masuk("koordinator")
        for data in ({"name": "X", "quota": "abc"}, {"name": "", "quota": "5"}, {"name": "X", "quota": "-5"}):
            self.assertEqual(k.post("/koordinator/ekskul/tambah", data=data).status_code, 302)
        self.assertEqual(Extracurricular.query.count(), 5)
        a = self.masuk("admin")
        base = {"name": "B", "password": "sandi-panjang-1", "nisn": ""}
        self.assertEqual(a.post("/admin/siswa/tambah", data={**base, "nis": "12345", "username": "dup"}).status_code, 302)
        for n in (1, 2):  # dua siswa tanpa NISN
            self.assertEqual(a.post("/admin/siswa/tambah", data={**base, "nis": f"70{n}", "username": f"tn{n}"}).status_code, 302)
        self.assertEqual(Student.query.count(), 3)

    def test_admin_menghubungkan_orangtua_dan_wali(self):
        a = self.masuk("admin")
        a.post("/admin/akun/tambah", data={"username": "ibu1", "password": "sandi-panjang-1",
                                           "role": "orangtua", "relasi": "12345"})
        u = User.query.filter_by(username="ibu1").first()
        self.assertTrue(Parent.query.filter_by(user_id=u.id).first())
        a.post("/admin/akun/tambah", data={"username": "wali2", "password": "sandi-panjang-1", "role": "wali"})
        w = User.query.filter_by(username="wali2").first()
        a.post(f"/admin/akun/{w.id}/hubungkan", data={"relasi": "XI-A"})
        self.assertEqual(Kelas.query.filter_by(name="XI-A").first().wali_kelas_id, w.id)
        self.assertEqual(a.get("/admin/akun").status_code, 200)


class Produksi(unittest.TestCase):
    def _app(self, env):
        app = create_app("testing")
        app.config["PRODUCTION"] = True
        with mock.patch.dict(os.environ, env):
            init_database(app)
        return app

    def test_tanpa_akun_demo_dan_admin_dari_env(self):
        app = self._app({"ADMIN_PASSWORD": "sandi-uji-produksi"})
        with app.app_context():
            self.assertEqual([u.username for u in User.query.all()], ["admin"])
            db.drop_all()

    def test_sandi_bawaan_ditolak_di_produksi(self):
        app = create_app("testing")
        with app.app_context():
            db.create_all()
            seed_initial_data(db)
            app.config["PRODUCTION"] = True
            res = app.test_client().post("/login", data={"username": "admin", "password": "admin123", "role": "admin"})
            self.assertEqual(res.status_code, 401)
            with mock.patch.dict(os.environ, {"ADMIN_PASSWORD": "sandi-uji-produksi"}):
                init_database(app)
            self.assertTrue(User.query.filter_by(username="admin").first().check_password("sandi-uji-produksi"))
            db.session.remove()
            db.drop_all()

    def test_secret_key_publik_ditolak_dan_driver_postgres(self):
        publik = "ekskul-madrasah-secret-key-prod-2026"
        with mock.patch.dict(os.environ, {"SECRET_KEY": publik, "DATABASE_URL": "postgres://u:p@h/db"}):
            self.assertNotEqual(get_secret_key(), publik)
            self.assertEqual(get_secret_key(), get_secret_key())
            self.assertTrue(get_database_uri().startswith("postgresql+psycopg2://"))

    def test_health(self):
        app = self._app({"ADMIN_PASSWORD": ""})
        for url in ("/health", "/api/health"):
            res = app.test_client().get(url)
            self.assertEqual(res.status_code, 200)
            self.assertFalse(res.get_json()["admin_siap"])
        for berkas in ("/.env", "/initial_data.json", "/instance/ekskul.db", "/vercel.json", "/backend/config.py"):
            self.assertEqual(app.test_client().get(berkas).status_code, 404, berkas)


class KebocoranBerkas(unittest.TestCase):
    def test_berkas_sensitif_tidak_dilacak_git(self):
        files = subprocess.check_output(["git", "ls-files"], cwd=ROOT_DIR, text=True).splitlines()
        buruk = [f for f in files if f == ".env" or f.endswith((".db", ".sqlite")) or "backup_data.json" in f
                 or f == "initial_data.json"]
        self.assertEqual(buruk, [])

    def test_tidak_ada_rahasia_di_konfigurasi_deploy(self):
        for nama in ("vercel.json", "docker-compose.yml"):
            isi = (ROOT_DIR / nama).read_text(encoding="utf-8")
            self.assertNotIn("Ketik123", isi)
            self.assertNotIn("ekskul-madrasah-secret", isi)
        self.assertNotIn("backup_data.py export", (ROOT_DIR / "upload_ke_github.bat").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
