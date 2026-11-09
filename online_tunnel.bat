@echo off
:: ============================================================================
:: ONLINE_TUNNEL.BAT - 1-Click Instant Online via Cloudflare Tunnel
:: Meng-online-kan server lokal ke internet publik secara instan tanpa akun
:: ============================================================================

setlocal enabledelayedexpansion
title Cloudflare Tunnel - Online Ekstrakurikuler Madrasah
cd /d "%~dp0"
set PORT=5000

echo.
echo ================================================================================
echo   INSTANT ONLINE TUNNEL (100%% GRATIS TANPA SETUP DOMAIN)
echo   Sistem Informasi Manajemen Ekstrakurikuler Madrasah
echo ================================================================================
echo.

:: ----------------------------------------------------------------------------
:: [1/3] Periksa Eksekutabel cloudflared
:: ----------------------------------------------------------------------------
set CF_EXE=cloudflared.exe
if exist "%~dp0cloudflared.exe" (
    set CF_CMD="%~dp0cloudflared.exe"
    goto RUN_CF
)

where cloudflared >nul 2>&1
if not errorlevel 1 (
    set CF_CMD=cloudflared
    goto RUN_CF
)

echo [*] cloudflared.exe belum ditemukan di komputer Anda.
echo [*] Mengunduh cloudflared (resmi dari Cloudflare GitHub)...
powershell -Command "[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12; (New-Object System.Net.WebClient).DownloadFile('https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe', '%~dp0cloudflared.exe')" >nul 2>&1

if exist "%~dp0cloudflared.exe" (
    echo [OK] cloudflared.exe berhasil diunduh.
    set CF_CMD="%~dp0cloudflared.exe"
) else (
    echo.
    echo [PERHATIAN] Gagal mengunduh otomatis karena koneksi internet sandbox/terbatas.
    echo     Anda dapat mengunduh cloudflared manual:
    echo     1. Buka: https://github.com/cloudflare/cloudflared/releases/latest
    echo     2. Unduh: cloudflared-windows-amd64.exe
    echo     3. Simpan di folder proyek ini dengan nama: cloudflared.exe
    echo.
    pause
    exit /b 1
)

:RUN_CF
:: ----------------------------------------------------------------------------
:: [2/3] Periksa Apakah Server Lokal Sudah Berjalan di Port 5000
:: ----------------------------------------------------------------------------
echo.
echo [2/3] Memeriksa status server lokal di port %PORT%...
powershell -Command "try { $t = New-Object System.Net.Sockets.TcpClient('127.0.0.1', %PORT%); $t.Close(); exit 0 } catch { exit 1 }" >nul 2>&1
if errorlevel 1 (
    echo [PERHATIAN] Server lokal belum aktif di port %PORT%.
    echo [*] Menyalakan server lokal Flask di latar belakang...
    start "Flask Server Lokal" cmd /c "deploy.bat 1"
    timeout /t 3 /nobreak >nul
) else (
    echo [OK] Server lokal terdeteksi aktif di port %PORT%.
)

:: ----------------------------------------------------------------------------
:: [3/3] Mulai Cloudflare Tunnel
:: ----------------------------------------------------------------------------
echo.
echo ================================================================================
echo   MEMBUKA TEROWONGAN ONLINE CLOUDFLARE KE: http://localhost:%PORT%
echo.
echo   Perhatikan teks di bawah ini!
echo   Cari baris yang memuat tautan berakhiran:
echo   --^> https://[nama-acak].trycloudflare.com
echo.
echo   Tautan tersebut adalah URL PUBLIK GRATIS yang bisa langsung diakses
echo   oleh siapa saja (guru, siswa, pimpinan) dari internet atau smartphone!
echo.
echo   Tekan Ctrl + C untuk mematikan tunnel online kapan saja.
echo ================================================================================
echo.

%CF_CMD% tunnel --url http://localhost:%PORT%
echo.
pause

