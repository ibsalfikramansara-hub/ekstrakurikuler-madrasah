@echo off
:: ============================================================================
:: DEPLOY.BAT - PUSAT KENDALI DEPLOYMENT & SISTEM
:: Sistem Informasi Manajemen Ekstrakurikuler Madrasah
:: ============================================================================

setlocal enabledelayedexpansion
title Sistem Manajemen Ekstrakurikuler Madrasah - Control Center
cd /d "%~dp0"
set PYTHONPATH=%~dp0
set FLASK_APP=backend.app:app
set FLASK_ENV=development
set FLASK_DEBUG=1
set PORT=5000

:MENU
cls
echo.
echo ================================================================================
echo   SISTEM INFORMASI MANAJEMEN EKSTRAKURIKULER MADRASAH
echo   Control Panel ^& One-Click Deployment Center
echo ================================================================================
echo.
echo   PILIH MENU OPERASI:
echo.
echo   [1] Jalankan Server Lokal (http://localhost:%PORT%)
echo   [2] Jalankan Automated Test Suite (Pengujian Sistem Menyeluruh)
echo   [3] Upload ^& Deploy ke GitHub ^& Vercel (1-Klik Serverless Online)
echo   [4] Backup / Ekspor Database ke instance\backup_data.json
echo   [5] Pulihkan / Impor Database dari instance\backup_data.json
echo   [6] Online-kan Server Lokal via Cloudflare Tunnel (Tanpa Setup)
echo   [7] Keluar
echo.
echo ================================================================================
set /p PILIHAN=">> Masukkan nomor pilihan [1-7]: "

if "%PILIHAN%"=="1" goto RUN_LOCAL
if "%PILIHAN%"=="2" goto RUN_TESTS
if "%PILIHAN%"=="3" goto RUN_GITHUB
if "%PILIHAN%"=="4" goto RUN_BACKUP
if "%PILIHAN%"=="5" goto RUN_RESTORE
if "%PILIHAN%"=="6" goto RUN_TUNNEL
if "%PILIHAN%"=="7" goto KELUAR

echo.
echo [PERHATIAN] Pilihan tidak valid. Silakan masukkan angka 1 sampai 7.
timeout /t 2 >nul
goto MENU


:: ============================================================================
:: [1] JALANKAN SERVER LOKAL
:: ============================================================================
:RUN_LOCAL
cls
echo.
echo ================================================================================
echo   [1] MENJALANKAN SERVER LOKAL
echo ================================================================================
echo.

echo [1/4] Memeriksa instalasi Python...
python --version >nul 2>&1
if errorlevel 1 (
    echo [PERHATIAN] Python tidak ditemukan di PATH sistem.
    echo     Silakan install Python dari https://python.org dan centang "Add Python to PATH".
    pause
    goto MENU
)
for /f "tokens=2 delims= " %%a in ('python --version 2^>^&1') do set PYVER=%%a
echo [OK] Python terdeteksi versi %PYVER%.

echo.
echo [2/4] Memeriksa file konfigurasi (.env)...
if not exist ".env" (
    if exist ".env.example" (
        copy .env.example .env >nul
        echo [OK] File .env otomatis disalin dari .env.example.
    ) else (
        echo FLASK_APP=backend/app.py > .env
        echo FLASK_ENV=development >> .env
        echo SECRET_KEY=ekskul-madrasah-secret-key-2026 >> .env
        echo DATABASE_URL=sqlite:///ekskul.db >> .env
        echo [OK] File .env dasar berhasil dibuat.
    )
) else (
    echo [OK] File .env siap.
)

echo.
echo [3/4] Memeriksa dependensi sistem...
python -c "import flask, flask_sqlalchemy, flask_login, flask_wtf" >nul 2>&1
if errorlevel 1 (
    echo [*] Menginstall paket dependensi dari requirements.txt...
    pip install -r requirements.txt
) else (
    echo [OK] Seluruh dependensi Python siap.
)

echo.
echo [4/4] Memeriksa database dan akun demo...
python -c "from backend.app import create_app; from backend.extensions import db; from backend.models import User; from backend.seed import seed_initial_data; app = create_app(); app.app_context().push(); db.create_all(); seed_initial_data(db)" >nul 2>&1
echo [OK] Database dan akun demo siap.

echo.
echo ================================================================================
echo   [SUKSES] APLIKASI AKTIF DI: http://localhost:%PORT%
echo.
echo   AKUN DEMO CEPAT (Tersedia Tombol 1-Klik di Halaman Login):
echo     - Admin / TU       : admin / admin123
echo     - Siswa            : siswa / siswa123
echo     - Pembina          : pembina / pembina123
echo     - Koordinator      : koordinator / koor123
echo     - Wali Kelas       : wali / wali123
echo     - Kepala Madrasah  : kepala / kepala123
echo     - Orang Tua        : ortu / ortu123
echo.
echo   Browser akan terbuka otomatis dalam 2 detik.
echo   Tekan Ctrl + C di jendela ini untuk mematikan server.
echo ================================================================================
echo.

start "" cmd /c "timeout /t 2 /nobreak >nul && start http://localhost:%PORT%"
python -m flask run --host=0.0.0.0 --port=%PORT%
echo.
pause
goto MENU


:: ============================================================================
:: [2] JALANKAN AUTOMATED TEST SUITE
:: ============================================================================
:RUN_TESTS
cls
echo.
echo ================================================================================
echo   [2] MENJALANKAN AUTOMATED TEST SUITE
echo ================================================================================
echo.
python -m unittest discover -s tests -t . -v
echo.
echo ================================================================================
echo   Pengujian selesai.
echo ================================================================================
echo.
pause
goto MENU


:: ============================================================================
:: [3] UPLOAD KE GITHUB & VERCEL
:: ============================================================================
:RUN_GITHUB
cls
call "%~dp0upload_ke_github.bat"
goto MENU


:: ============================================================================
:: [4] BACKUP DATA KE JSON
:: ============================================================================
:RUN_BACKUP
cls
echo.
echo ================================================================================
echo   [4] EKSPOR DATA KE instance\backup_data.json
echo ================================================================================
echo.
python backend/backup_data.py export
echo.
pause
goto MENU


:: ============================================================================
:: [5] PULIHKAN DATA DARI JSON
:: ============================================================================
:RUN_RESTORE
cls
echo.
echo ================================================================================
echo   [5] PULIHKAN DATA DARI instance\backup_data.json
echo ================================================================================
echo.
python backend/backup_data.py import
echo.
pause
goto MENU


:: ============================================================================
:: [6] TUNNELING CLOUDFLARE
:: ============================================================================
:RUN_TUNNEL
cls
call "%~dp0online_tunnel.bat"
goto MENU


:: ============================================================================
:: [7] KELUAR
:: ============================================================================
:KELUAR
cls
echo Terima kasih telah menggunakan Sistem Ekstrakurikuler Madrasah.
exit /b 0
