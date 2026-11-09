@echo off
:: ============================================================================
:: UPLOAD_KE_GITHUB.BAT - One-Click Git & Vercel Deployment Center
:: Sistem Informasi Manajemen Ekstrakurikuler Madrasah
:: ============================================================================

setlocal enabledelayedexpansion
title Deploy ke GitHub dan Vercel - Ekstrakurikuler Madrasah
cd /d "%~dp0"

echo.
echo ================================================================================
echo   ONE-CLICK UPLOAD KE GITHUB DAN VERCEL (100%% GRATIS)
echo   Sistem Informasi Manajemen Ekstrakurikuler Madrasah
echo ================================================================================
echo.

:: ----------------------------------------------------------------------------
:: [1/5] Periksa Git di Komputer
:: ----------------------------------------------------------------------------
echo [1/5] Memeriksa instalasi Git...
where git >nul 2>&1
if errorlevel 1 (
    echo.
    echo [PERHATIAN] Program Git belum terpasang di komputer Anda.
    echo     Silakan unduh Git dari: https://git-scm.com/download/win
    echo     Pastikan centang "Add Git to PATH" saat instalasi.
    echo.
    goto KELUAR_DENGAN_PAUSE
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
    echo [OK] Repositori lokal berhasil dibuat dengan branch main.
) else (
    echo [OK] Repositori Git lokal sudah aktif.
)

:: Pastikan identitas git lokal sudah terkonfigurasi
git config user.name >nul 2>&1
if errorlevel 1 git config user.name "Madrasah Developer"
git config user.email >nul 2>&1
if errorlevel 1 git config user.email "dev@madrasah.local"

:: Pastikan branch utama bernama main
git branch -M main >nul 2>&1

:: ----------------------------------------------------------------------------
:: [3/5] Periksa Remote GitHub (origin)
:: ----------------------------------------------------------------------------
echo.
echo [3/5] Memeriksa tautan remote GitHub (origin)...
git remote get-url origin >nul 2>&1
if not errorlevel 1 goto REMOTE_SUDAH_ADA

echo.
echo --------------------------------------------------------------------------------
echo [PERHATIAN] Repositori GitHub belum terhubung!
echo     Silakan ikuti 3 langkah mudah berikut:
echo.
echo     1. Buka browser: https://github.com/new
echo     2. Buat repositori baru (misal: ekstrakurikuler-madrasah)
echo        - Pilih Public atau Private
echo        - JANGAN centang "Add a README file"
echo        - JANGAN centang .gitignore
echo     3. Klik tombol hijau "Create repository", lalu salin URL HTTPS-nya
echo        Contoh: https://github.com/nama-anda/ekstrakurikuler-madrasah.git
echo --------------------------------------------------------------------------------
echo.

:INPUT_REMOTE
set /p REPO_URL=">> Tempel (Paste) URL GitHub Anda di sini lalu tekan Enter: "
if "!REPO_URL!"=="" (
    echo [PERHATIAN] URL tidak boleh kosong. Silakan coba lagi.
    echo.
    goto INPUT_REMOTE
)

git remote add origin !REPO_URL!
if errorlevel 1 (
    git remote set-url origin !REPO_URL!
)
echo [OK] Remote GitHub berhasil disetel ke: !REPO_URL!
goto REMOTE_SELESAI

:REMOTE_SUDAH_ADA
for /f "tokens=*" %%r in ('git remote get-url origin') do set CURRENT_REMOTE=%%r
echo [OK] Terhubung ke remote: !CURRENT_REMOTE!
echo.
echo Ingin mengganti URL GitHub remote di atas?
set /p UBAH_REMOTE="Ketik 'y' untuk ganti URL, atau tekan ENTER untuk lanjut: "
if /i "!UBAH_REMOTE!"=="y" (
    set /p REPO_URL=">> Masukkan URL GitHub baru: "
    if not "!REPO_URL!"=="" (
        git remote set-url origin !REPO_URL!
        echo [OK] Remote berhasil diubah ke: !REPO_URL!
    )
)

:REMOTE_SELESAI

:: ----------------------------------------------------------------------------
:: [4/5] Sinkronisasi Data Seed Terkini
:: ----------------------------------------------------------------------------
echo.
echo [4/5] Memperbarui berkas initial_data.json untuk auto-seeding Vercel...
python backend/backup_data.py export >nul 2>&1
if exist "initial_data.json" (
    echo [OK] initial_data.json siap disertakan.
) else (
    echo [*] Melanjutkan dengan data seed bawaan.
)

:: ----------------------------------------------------------------------------
:: [5/5] Stage, Commit, dan Push ke GitHub
:: ----------------------------------------------------------------------------
echo.
echo [5/5] Menyiapkan dan mengunggah kode ke GitHub...
git add .

set TIMESTAMP=%date% %time%
git commit -m "Auto deploy: %TIMESTAMP%" >nul 2>&1
if errorlevel 1 (
    echo [*] Tidak ada berkas baru yang berubah, melanjutkan proses push...
) else (
    echo [OK] Perubahan berhasil di-commit secara lokal.
)

echo.
echo [*] Mengirim kode ke branch 'main' di GitHub...
echo     PENTING: Jika muncul pop-up otentikasi browser GitHub,
echo     silakan klik "Sign in with your browser" untuk login.
echo.

git push -u origin main
if not errorlevel 1 goto PUSH_SUKSES

:: Jika push gagal, coba pull --rebase lalu push kembali
echo.
echo [PERHATIAN] Push pertama ditolak karena GitHub remote memiliki perubahan berbeda.
echo [*] Mencoba sinkronisasi otomatis (git pull --rebase)...
git pull --rebase origin main
echo [*] Mencoba push ulang ke GitHub...
git push -u origin main
if not errorlevel 1 goto PUSH_SUKSES

echo.
echo ================================================================================
echo [PERHATIAN] PUSH GAGAL
echo     Kemungkinan penyebab:
echo     1. URL GitHub salah atau Anda belum login ke akun GitHub di browser.
echo     2. Repositori di GitHub belum dibuat.
echo     3. Hak akses tidak mencukupi.
echo.
echo     Tips: Coba buka URL remote GitHub Anda di browser dan pastikan repositori
echo     tersebut benar-benar sudah ada.
echo ================================================================================
goto KELUAR_DENGAN_PAUSE

:PUSH_SUKSES
echo.
echo ================================================================================
echo   [SUKSES 100%%] KODE BERHASIL DIUNGGAH KE GITHUB!
echo ================================================================================
echo.
echo   LANGKAH TERAKHIR - MENGHUBUNGKAN KE VERCEL (CUKUP SEKALI SAJA):
echo   1. Buka website: https://vercel.com
echo   2. Login menggunakan akun GitHub Anda.
echo   3. Klik tombol "Add New..." lalu pilih "Project".
echo   4. Cari repositori GitHub yang baru saja Anda upload, lalu klik "Import".
echo   5. Pada bagian Framework Preset, biarkan "Other".
echo   6. Klik tombol biru "Deploy".
echo.
echo   Dalam 1-2 menit, aplikasi Anda akan aktif live dengan domain gratis:
echo   --^> https://nama-proyek-anda.vercel.app
echo.
echo   Setiap kali Anda menjalankan upload_ke_github.bat di masa mendatang,
echo   Vercel akan OTOMATIS meng-update website secara live dalam hitungan detik!
echo ================================================================================
echo.

:KELUAR_DENGAN_PAUSE
echo Tekan sembarang tombol untuk menutup jendela ini...
pause >nul
