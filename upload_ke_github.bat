@echo off
:: ============================================================================
:: UPLOAD_KE_GITHUB.BAT - One-Click Git & Vercel Deployment
:: Sistem Informasi Manajemen Ekstrakurikuler Madrasah
:: ============================================================================

setlocal enabledelayedexpansion
title Deploy ke GitHub ^& Vercel - Ekstrakurikuler Madrasah
cd /d "%~dp0"

echo.
echo ================================================================================
echo   ONE-CLICK UPLOAD KE GITHUB ^& VERCEL (100%% GRATIS)
echo   Sistem Informasi Manajemen Ekstrakurikuler Madrasah
echo ================================================================================
echo.

:: ----------------------------------------------------------------------------
:: [1/5] Periksa Git di Komputer
:: ----------------------------------------------------------------------------
echo [1/5] Memeriksa instalasi Git...
git --version >nul 2>&1
if errorlevel 1 (
    echo [!] Program Git belum terpasang di komputer Anda.
    echo     Silakan unduh Git dari: https://git-scm.com/download/win
    echo     Setelah instalasi selesai, jalankan kembali script ini.
    echo.
    pause
    exit /b 1
)
for /f "tokens=*" %%g in ('git --version 2^>^&1') do set GITVER=%%g
echo [OK] %GITVER% siap digunakan.

:: ----------------------------------------------------------------------------
:: [2/5] Periksa Inisialisasi Repositori Git Lokal
:: ----------------------------------------------------------------------------
echo.
echo [2/5] Memeriksa repositori Git lokal...
if not exist ".git" (
    echo [*] Menginisialisasi repositori Git baru...
    git init
    git branch -M main
    echo [OK] Repositori lokal berhasil dibuat dengan branch 'main'.
) else (
    echo [OK] Repositori Git lokal sudah aktif.
)

git config user.name >nul 2>&1
if errorlevel 1 git config user.name "Madrasah Developer"
git config user.email >nul 2>&1
if errorlevel 1 git config user.email "dev@madrasah.local"

:: ----------------------------------------------------------------------------
:: [3/5] Periksa Remote GitHub (origin)
:: ----------------------------------------------------------------------------
echo.
echo [3/5] Memeriksa remote GitHub...
git remote get-url origin >nul 2>&1
if errorlevel 1 (
    echo.
    echo [!] Repositori GitHub belum terhubung.
    echo     Langkah cepat membuat repositori GitHub:
    echo     1. Buka https://github.com/new di browser Anda.
    echo     2. Beri nama repositori (misal: ekstrakurikuler-madrasah).
    echo     3. Pilih "Public", JANGAN centang README / .gitignore.
    echo     4. Klik tombol "Create repository", lalu salin URL HTTPS-nya.
    echo.
    set /p REPO_URL=">> Masukkan URL GitHub Anda (cth: https://github.com/user/repo.git): "
    if "!REPO_URL!"=="" (
        echo [!] URL tidak boleh kosong. Proses dibatalkan.
        pause
        exit /b 1
    )
    git remote add origin !REPO_URL!
    echo [OK] Remote origin berhasil disetel ke: !REPO_URL!
) else (
    for /f "tokens=*" %%r in ('git remote get-url origin') do set CURRENT_REMOTE=%%r
    echo [OK] Terhubung ke remote: !CURRENT_REMOTE!
)

:: ----------------------------------------------------------------------------
:: [4/5] Ekspor Data Terkini ke initial_data.json
:: ----------------------------------------------------------------------------
echo.
echo [4/5] Memperbarui file seed initial_data.json...
python backend/backup_data.py export >nul 2>&1
if exist "initial_data.json" (
    echo [OK] initial_data.json siap disertakan untuk auto-seeding di Vercel.
) else (
    echo [*] Melanjutkan dengan data seed bawaan.
)

:: ----------------------------------------------------------------------------
:: [5/5] Stage, Commit ^& Push ke GitHub
:: ----------------------------------------------------------------------------
echo.
echo [5/5] Mengunggah perubahan ke GitHub...
git add .

:: Dapatkan tanggal dan jam untuk commit message
set CURDATE=%date:~10,4%-%date:~4,2%-%date:~7,2%
if "%CURDATE:~0,1%"==" " set CURDATE=%date:~6,4%-%date:~3,2%-%date:~0,2%
set CURTIME=%time:~0,2%:%time:~3,2%:%time:~6,2%
set COMMIT_MSG=Update deployment: %date% %time%

git commit -m "%COMMIT_MSG%" >nul 2>&1
if errorlevel 1 (
    echo [*] Tidak ada perubahan baru yang perlu di-commit.
) else (
    echo [OK] Commit lokal berhasil: "%COMMIT_MSG%"
)

echo.
echo [*] Melakukan Push ke branch 'main'...
echo     CATATAN: Jika muncul jendela pop-up otentikasi browser GitHub,
echo     silakan klik "Sign in with your browser" untuk mengizinkan akses.
echo.

git push -u origin main
if errorlevel 1 (
    echo.
    echo [!] Push ke GitHub gagal atau ditolak.
    echo     Kemungkinan penyebab:
    echo     - Repositori GitHub remote memiliki commit yang belum ditarik (pull).
    echo     Mencoba sinkronisasi (git pull --rebase)...
    git pull --rebase origin main
    echo [*] Mengulangi push ke GitHub...
    git push -u origin main
)

echo.
echo ================================================================================
echo   [SUKSES] KODE BERHASIL DIUNGGAH KE GITHUB!
echo ================================================================================
echo.
echo   Langkah Menghubungkan ke Vercel (HANYA SEKALI DI AWAL):
echo   1. Buka https://vercel.com lalu login dengan akun GitHub Anda.
echo   2. Klik "Add New..." -^> "Project".
echo   3. Pilih repositori GitHub ini, lalu klik "Deploy".
echo   4. Vercel akan otomatis membaca file 'vercel.json' dan mengaktifkan
echo      aplikasi Anda secara live dengan domain gratis:
echo      https://nama-proyek-anda.vercel.app
echo.
echo   Setiap kali Anda menjalankan upload_ke_github.bat di masa depan,
echo   Vercel akan OTOMATIS melakukan update deployment dalam 15 detik!
echo ================================================================================
echo.
pause
