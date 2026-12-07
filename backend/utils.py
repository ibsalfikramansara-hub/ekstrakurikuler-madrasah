"""Helper validasi, waktu WIB, dan keamanan yang dipakai lintas rute."""

import re
from datetime import datetime, timedelta

# Sandi yang pernah dipublikasikan di repo/README: tidak boleh dipakai di produksi.
SANDI_BAWAAN = {"admin123", "siswa123", "pembina123", "koor123", "wali123",
                "kepala123", "ortu123", "madrasah123"}
PANJANG_SANDI_MIN = 8
HARI = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu"]


def sekarang_wib():
    return datetime.utcnow() + timedelta(hours=7)


def ke_wib(nilai, fmt="%d/%m/%Y %H:%M"):
    return (nilai + timedelta(hours=7)).strftime(fmt) if nilai else "-"


def cek_username(username):
    if not re.fullmatch(r"[A-Za-z0-9_.\-]{3,50}", username or ""):
        return "Username 3-50 karakter: huruf, angka, titik, garis bawah, atau strip."
    return None


def cek_sandi(password):
    if len(password or "") < PANJANG_SANDI_MIN:
        return f"Kata sandi minimal {PANJANG_SANDI_MIN} karakter."
    if password.lower() in SANDI_BAWAAN:
        return "Kata sandi tersebut sudah umum diketahui. Gunakan yang lain."
    return None


def teks(form, nama, maks=150):
    return (form.get(nama) or "").strip()[:maks]


def sel_aman(nilai):
    """Cegah formula injection di Excel."""
    if isinstance(nilai, str) and nilai[:1] in ("=", "+", "-", "@", "\t", "\r") and nilai != "-":
        return "'" + nilai
    return nilai
