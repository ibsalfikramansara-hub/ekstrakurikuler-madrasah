"""
Setup script untuk inisialisasi database dan seed data awal.
Jalankan: python setup.py
"""

import os
import subprocess
import sys

def run(cmd):
    print(f"▶ {cmd}")
    result = subprocess.run(cmd, shell=True)
    if result.returncode != 0:
        print(f"❌ Gagal: {cmd}")
        sys.exit(1)

def main():
    print("=" * 60)
    print("  SETUP SISTEM EKSTRAKURIKULER MADRASAH")
    print("=" * 60)

    # Cek .env
    if not os.path.exists(".env"):
        if os.path.exists(".env.example"):
            print("\n📄 Membuat .env dari .env.example...")
            run("cp .env.example .env")
            print("⚠️  Edit .env dan sesuaikan DATABASE_URL sebelum melanjutkan!")
            return
        else:
            print("❌ File .env.example tidak ditemukan.")
            return

    print("\n🔧 Menginstall dependensi...")
    run("pip install -r requirements.txt")

    print("\n🗄️  Inisialisasi migrasi database...")
    if not os.path.exists("migrations/versions"):
        run("flask db init")

    print("\n📦 Membuat migrasi awal...")
    run("flask db migrate -m 'Initial migration'")

    print("\n⬆️  Menerapkan migrasi ke database...")
    run("flask db upgrade")

    print("\n🌱 Seeding data awal...")
    run("python backend/seed.py")

    print("\n" + "=" * 60)
    print("  ✅ SETUP SELESAI!")
    print("=" * 60)
    print("\nJalankan aplikasi dengan: flask run")
    print("Buka: http://localhost:5000")
    print("\nAkun demo: admin/admin123, siswa/siswa123, dll.")
    print("Lihat backend/seed.py untuk daftar lengkap akun.")

if __name__ == "__main__":
    main()