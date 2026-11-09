"""
Script seeding data awal untuk development & deployment online.
Jalankan: python backend/seed.py
"""

import sys
from pathlib import Path
from datetime import date, time

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.models import (
    User, Student, Kelas, Extracurricular, Schedule, SystemSetting,
    Registration, Session, Attendance, Material, Achievement, Parent
)


def seed_initial_data(db_instance=None):
    """
    Fungsi idempotent untuk mengisi data awal jika database masih kosong.
    Aman dipanggil berulang kali karena memeriksa data yang sudah ada.
    """
    if db_instance is None:
        from backend.extensions import db
        db_instance = db

    # Helper buat user jika belum ada
    def buat_user(username, password, role, ref_id=None):
        u = User.query.filter_by(username=username).first()
        if not u:
            u = User(username=username, role=role, reference_id=ref_id, is_active=True)
            u.set_password(password)
            db_instance.session.add(u)
            db_instance.session.flush()
        return u

    # 1. USERS & ROLES
    admin = buat_user("admin", "admin123", "admin")
    kepala = buat_user("kepala", "kepala123", "kepala")
    koordinator = buat_user("koordinator", "koor123", "koordinator")
    wali = buat_user("wali", "wali123", "wali")
    ortu = buat_user("ortu", "ortu123", "orangtua")
    siswa_user = buat_user("siswa", "siswa123", "siswa")

    # Pembina per cabang ekskul
    pembina_pramuka = buat_user("pembina", "pembina123", "pembina")
    pembina_pmr = buat_user("pembina_pmr", "pembina123", "pembina")
    pembina_futsal = buat_user("pembina_futsal", "pembina123", "pembina")
    pembina_english = buat_user("pembina_english", "pembina123", "pembina")
    pembina_paskibra = buat_user("pembina_paskibra", "pembina123", "pembina")
    db_instance.session.commit()

    # 2. KELAS
    kelas_10a = Kelas.query.filter_by(name="X-A").first()
    if not kelas_10a:
        kelas_10a = Kelas(name="X-A", wali_kelas_id=wali.id)
        db_instance.session.add(kelas_10a)

    kelas_10b = Kelas.query.filter_by(name="X-B").first()
    if not kelas_10b:
        kelas_10b = Kelas(name="X-B")
        db_instance.session.add(kelas_10b)
    db_instance.session.commit()

    # 3. SISWA
    siswa = Student.query.filter_by(nis="12345").first()
    if not siswa:
        siswa = Student(
            nis="12345", nisn="9876543210", name="Ahmad Rofi'i",
            class_id=kelas_10a.id, user_id=siswa_user.id
        )
        db_instance.session.add(siswa)
        db_instance.session.commit()

    # 4. ORANG TUA
    parent = Parent.query.filter_by(student_id=siswa.id).first()
    if not parent:
        parent = Parent(
            student_id=siswa.id,
            name="Bapak Ahmad",
            phone="08123456789",
            email="ayah@example.com",
            user_id=ortu.id,
            relationship="Ayah"
        )
        db_instance.session.add(parent)
        db_instance.session.commit()

    # 5. EKSTRAKURIKULER
    def get_or_create_ekskul(name, desc, quota, supervisor_id, category):
        e = Extracurricular.query.filter_by(name=name).first()
        if not e:
            e = Extracurricular(name=name, description=desc, quota=quota, supervisor_id=supervisor_id, category=category, is_active=True)
            db_instance.session.add(e)
            db_instance.session.flush()
        return e

    ekskul_pramuka = get_or_create_ekskul("Pramuka", "Kegiatan pramuka untuk membangun karakter dan ketrampilan hidup", 30, pembina_pramuka.id, "Kepemimpinan")
    ekskul_pmr = get_or_create_ekskul("PMR", "Palang Merah Remaja - kegiatan kemanusiaan dan penanganan medis pertama", 25, pembina_pmr.id, "Kesehatan")
    ekskul_futsal = get_or_create_ekskul("Futsal", "Kegiatan olahraga futsal untuk kesehatan dan prestasi turnamen", 20, pembina_futsal.id, "Olahraga")
    ekskul_english = get_or_create_ekskul("English Club", "Meningkatkan keterampilan percakapan dan debat bahasa Inggris", 25, pembina_english.id, "Bahasa")
    ekskul_paskibra = get_or_create_ekskul("Paskibraka", "Pasukan Pengibar Bendera Pusaka dan baris berbaris", 15, pembina_paskibra.id, "Kepemimpinan")
    db_instance.session.commit()

    # 6. JADWAL
    if Schedule.query.count() == 0:
        jadwal_list = [
            Schedule(extracurricular_id=ekskul_pramuka.id, day_of_week="Senin", start_time=time(14, 0), end_time=time(16, 0), location="Lapangan Utama"),
            Schedule(extracurricular_id=ekskul_pmr.id, day_of_week="Selasa", start_time=time(14, 0), end_time=time(16, 0), location="Lab IPA"),
            Schedule(extracurricular_id=ekskul_futsal.id, day_of_week="Rabu", start_time=time(15, 0), end_time=time(17, 0), location="Lapangan Futsal"),
            Schedule(extracurricular_id=ekskul_english.id, day_of_week="Kamis", start_time=time(14, 0), end_time=time(16, 0), location="Ruang Bahasa"),
            Schedule(extracurricular_id=ekskul_paskibra.id, day_of_week="Jumat", start_time=time(14, 0), end_time=time(16, 0), location="Lapangan Upacara"),
        ]
        db_instance.session.add_all(jadwal_list)
        db_instance.session.commit()

    # 7. PENDAFTARAN EKSKUL SISWA
    reg = Registration.query.filter_by(student_id=siswa.id, extracurricular_id=ekskul_pramuka.id).first()
    if not reg:
        reg = Registration(student_id=siswa.id, extracurricular_id=ekskul_pramuka.id, status="approved")
        db_instance.session.add(reg)
        db_instance.session.commit()

    # 8. PENGATURAN SISTEM
    def set_default_setting(key, val, desc):
        s = SystemSetting.query.filter_by(key=key).first()
        if not s:
            s = SystemSetting(key=key, value=val, description=desc)
            db_instance.session.add(s)

    set_default_setting("semester", "Ganjil 2026/2027", "Semester aktif")
    set_default_setting("kategori_absensi", "hadir,izin,sakit,alpa", "Kategori kehadiran")
    set_default_setting("kategori_capaian", "A,B,C,D,E", "Skala penilaian capaian")
    db_instance.session.commit()

    return True


if __name__ == "__main__":
    from backend.app import create_app
    from backend.extensions import db
    app = create_app()
    with app.app_context():
        db.create_all()
        seed_initial_data(db)
        print("✅ Seed data berhasil diverifikasi/dibuat!")
        print("🔑 Akun demo tersedia:")
        print("   - admin / admin123")
        print("   - siswa / siswa123")
        print("   - pembina / pembina123")
        print("   - koordinator / koor123")
        print("   - wali / wali123")
        print("   - kepala / kepala123")
        print("   - ortu / ortu123")
