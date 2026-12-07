"""
Automated Test Suite - Sistem Manajemen Ekstrakurikuler Madrasah
Menguji seluruh alur kerja utama (Auth, RBAC, Dashboards, Workflow, Null-Safety).
"""

import sys
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.app import create_app
from backend.extensions import db
from backend.models import User, Student, Kelas, Extracurricular, Registration, Schedule, Session
from backend.seed import seed_initial_data
from backend.auth import sidik_sandi


class EkstrakurikulerTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Config "testing" harus dipilih saat create_app agar database asli tidak tersentuh
        cls.app = create_app("testing")
        assert str(cls.app.config["SQLALCHEMY_DATABASE_URI"]) == "sqlite:///:memory:"
        with cls.app.app_context():
            assert db.engine.url.database == ":memory:", "Tes tidak boleh memakai database asli"

    def setUp(self):
        self.client = self.app.test_client()
        self.ctx = self.app.app_context()
        self.ctx.push()
        db.create_all()
        seed_initial_data(db)

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.ctx.pop()

    # =========================================================================
    # 1. TEST SYSTEM HEALTH & PUBLIC ROUTES
    # =========================================================================
    def test_01_health_check(self):
        res = self.client.get("/health")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"ok", res.data)

    def test_02_login_page_renders(self):
        res = self.client.get("/login")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Masuk ke Portal", res.data)

    def test_03_register_page_renders(self):
        res = self.client.get("/register")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Buat Akun Baru", res.data)

    # =========================================================================
    # 2. TEST AUTHENTICATION & LOGIN WORKFLOW
    # =========================================================================
    def test_04_successful_admin_login(self):
        res = self.client.post("/login", data={
            "username": "admin",
            "password": "admin123",
            "role": "admin"
        }, follow_redirects=True)
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Manajemen Sistem", res.data)

    def test_05_failed_login_wrong_password(self):
        res = self.client.post("/login", data={
            "username": "admin",
            "password": "wrongpassword",
            "role": "admin"
        }, follow_redirects=True)
        self.assertEqual(res.status_code, 401)
        self.assertIn(b"salah", res.data)

    def test_06_failed_login_role_mismatch(self):
        res = self.client.post("/login", data={
            "username": "admin",
            "password": "admin123",
            "role": "siswa"
        }, follow_redirects=True)
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Role tidak sesuai", res.data)

    def test_07_logout(self):
        with self.client.session_transaction() as sess:
            sess["user_id"] = 1
            sess["user_role"] = "admin"
            sess["sidik"] = sidik_sandi(db.session.get(User, 1))
        res = self.client.get("/logout", follow_redirects=True)
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"keluar dari sistem", res.data)

    # =========================================================================
    # 3. TEST ROLE DASHBOARDS & NULL-SAFETY
    # =========================================================================
    def _login_as_role(self, role):
        user = User.query.filter_by(role=role).first()
        with self.client.session_transaction() as sess:
            sess["user_id"] = user.id
            sess["user_role"] = user.role
            sess["username"] = user.username
            sess["sidik"] = sidik_sandi(user)
        return user

    def test_08_admin_dashboard(self):
        self._login_as_role("admin")
        res = self.client.get("/admin/dashboard")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Manajemen Sistem", res.data)

    def test_09_siswa_dashboard(self):
        self._login_as_role("siswa")
        res = self.client.get("/siswa/dashboard")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Selamat datang", res.data)

    def test_10_pembina_dashboard(self):
        self._login_as_role("pembina")
        res = self.client.get("/pembina/dashboard")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Dashboard Pembina", res.data)

    def test_11_koordinator_dashboard(self):
        self._login_as_role("koordinator")
        res = self.client.get("/koordinator/dashboard")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Dashboard Koordinator", res.data)

    def test_12_wali_dashboard(self):
        self._login_as_role("wali")
        res = self.client.get("/wali/dashboard")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Dashboard Wali Kelas", res.data)

    def test_13_kepala_dashboard(self):
        self._login_as_role("kepala")
        res = self.client.get("/kepala/dashboard")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Dashboard Monitoring", res.data)

    def test_14_orangtua_dashboard_null_safe(self):
        # Akun ortu dengan anak
        self._login_as_role("orangtua")
        res = self.client.get("/orangtua/dashboard")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Ringkasan", res.data)

        # Buat user ortu baru tanpa data anak (Null Safety Test)
        new_ortu = User(username="ortu_baru", role="orangtua", is_active=True)
        new_ortu.set_password("pass123")
        db.session.add(new_ortu)
        db.session.commit()

        with self.client.session_transaction() as sess:
            sess["user_id"] = new_ortu.id
            sess["user_role"] = "orangtua"
            sess["username"] = "ortu_baru"
            sess["sidik"] = sidik_sandi(new_ortu)

        res_null = self.client.get("/orangtua/dashboard")
        self.assertEqual(res_null.status_code, 200)
        self.assertIn(b"Data Anak Belum Terhubung", res_null.data)

    # =========================================================================
    # 4. TEST RBAC (ACCESS CONTROL SECURITY)
    # =========================================================================
    def test_15_rbac_siswa_cannot_access_admin_panel(self):
        self._login_as_role("siswa")
        res = self.client.get("/admin/dashboard", follow_redirects=True)
        self.assertIn(res.status_code, [403, 200])
        # Tidak boleh melihat menu rahasia admin
        self.assertNotIn(b"Audit Trail", res.data)

    def test_16_rbac_unauthenticated_cannot_access_dashboard(self):
        res = self.client.get("/siswa/dashboard", follow_redirects=True)
        self.assertEqual(res.status_code, 200)
        # Diarahkan kembali ke form login
        self.assertIn(b"Masuk ke Portal", res.data)

    # =========================================================================
    # 5. TEST ADMIN WORKFLOWS
    # =========================================================================
    def test_17_admin_tambah_akun(self):
        self._login_as_role("admin")
        res = self.client.post("/admin/akun/tambah", data={
            "username": "guru_baru",
            "password": "password123",
            "role": "pembina"
        }, follow_redirects=True)
        self.assertEqual(res.status_code, 200)
        self.assertTrue(User.query.filter_by(username="guru_baru").first() is not None)

    def test_18_admin_reset_password(self):
        self._login_as_role("admin")
        target_user = User.query.filter_by(username="siswa").first()
        res = self.client.post(f"/admin/akun/{target_user.id}/reset-password", data={
            "new_password": "newpassword123"
        }, follow_redirects=True)
        self.assertEqual(res.status_code, 200)
        self.assertTrue(target_user.check_password("newpassword123"))

    # =========================================================================
    # 6. TEST SISWA & KOORDINATOR WORKFLOW (REGISTRATION & APPROVAL)
    # =========================================================================
    def test_19_ekskul_registration_and_approval(self):
        # 1. Siswa mendaftar ekskul PMR
        self._login_as_role("siswa")
        ekskul_pmr = Extracurricular.query.filter_by(name="PMR").first()
        res_daftar = self.client.post(f"/siswa/ekskul/{ekskul_pmr.id}/daftar")
        self.assertEqual(res_daftar.status_code, 200)

        # 2. Koordinator melihat pendaftaran
        self._login_as_role("koordinator")
        res_koor = self.client.get("/koordinator/persetujuan")
        self.assertEqual(res_koor.status_code, 200)

    # =========================================================================
    # 7. TEST PEMBINA WORKFLOW (BUKA SESI)
    # =========================================================================
    def test_20_pembina_buka_sesi(self):
        self._login_as_role("pembina")
        ekskul_pramuka = Extracurricular.query.filter_by(name="PMR").first()
        # Jadikan pembina sebagai supervisor
        pembina = User.query.filter_by(role="pembina").first()
        ekskul_pramuka.supervisor_id = pembina.id
        db.session.commit()

        res_buka = self.client.post("/pembina/sesi/buka", data={
            "ekskul_id": ekskul_pramuka.id,
            "tanggal": "2026-11-15",
            "notes": "Latihan Pertolongan Pertama"
        }, follow_redirects=True)
        self.assertEqual(res_buka.status_code, 200)
        self.assertTrue(Session.query.filter_by(extracurricular_id=ekskul_pramuka.id, notes="Latihan Pertolongan Pertama").first() is not None)

    # =========================================================================
    # 8. TEST REPORT EXPORT
    # =========================================================================
    def test_21_koordinator_export_excel(self):
        self._login_as_role("koordinator")
        res = self.client.get("/koordinator/laporan?format=excel")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.mimetype, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


if __name__ == "__main__":
    unittest.main()

