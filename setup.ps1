# ============================================================================
# SETUP.PS1 - Sistem Manajemen Ekstrakurikuler Madrasah
# One-click setup untuk PowerShell
# Jalankan: Klik kanan file ini pilih "Run with PowerShell"
# ============================================================================

Write-Host "`n================================================================================"
Write-Host "   SISTEM MANAJEMEN KEGIATAN EKSTRAKURIKULER MADRASAH"
Write-Host "   One-Click Setup & Deployment Lokal"
Write-Host "================================================================================`n"

$ErrorActionPreference = "Continue"

# Fungsi helper
function Write-Step($msg) { Write-Host "`n[$msg]" -ForegroundColor Cyan }
function Write-Ok($msg) { Write-Host "  [OK] $msg" -ForegroundColor Green }
function Write-Err($msg) { Write-Host "  [!] $msg" -ForegroundColor Red }
function Write-Info($msg) { Write-Host "     $msg" -ForegroundColor Gray }

# ============================================================================
# Langkah 1: Cek Python
# ============================================================================
Write-Step "1/6 Memeriksa Python..."
$pythonCheck = Get-Command python -ErrorAction SilentlyContinue
if (-not $pythonCheck) {
    Write-Err "PYTHON TIDAK DITEMUKAN"
    Write-Info "Silakan install Python dari https://python.org"
    Write-Info "Pastikan centang 'Add Python to PATH' saat instalasi."
    Read-Host "Tekan Enter untuk keluar"
    exit 1
} else {
    $ver = $pythonCheck.Source | Select-String -Pattern "Python\\d+" | ForEach-Object { $_.Matches[0].Value }
    Write-Ok "Python terinstall"
}

# ============================================================================
# Langkah 2: Cek PostgreSQL
# ============================================================================
Write-Step "2/6 Memeriksa PostgreSQL..."
$psqlCheck = Get-Command psql -ErrorAction SilentlyContinue
if (-not $psqlCheck) {
    Write-Err "POSTGRESQL TIDAK DITEMUKAN"
    Write-Info "Silakan install PostgreSQL dari https://enterprisedb.com"
    Write-Info "Atau cari 'PostgreSQL' di Microsoft Store"
    Write-Info ""
    Write-Info "Setelah install, pastikan:"
    Write-Info "  - Service PostgreSQL sedang RUNNING"
    Write-Info "  - Database 'ekskurikuler_madrasah' sudah dibuat"
    Read-Host "Tekan Enter untuk keluar"
    exit 1
} else {
    Write-Ok "PostgreSQL terinstall"
}

# Cek koneksi PostgreSQL
Write-Info "Mengecek koneksi ke PostgreSQL..."
try {
    $connTest = psql -U postgres -d postgres -c "SELECT 1;" 2>$null
    if ($LASTEXITCODE -ne 0) {
        Write-Err "Tidak dapat terhubung ke PostgreSQL."
        Write-Info "Pastikan service PostgreSQL berjalan dan password benar."
        Read-Host "Tekan Enter untuk keluar"
        exit 1
    } else {
        Write-Ok "Koneksi PostgreSQL berhasil"
    }
} catch {
    Write-Err "Gagal terhubung ke PostgreSQL: $_"
    Read-Host "Tekan Enter untuk keluar"
    exit 1
}

# ============================================================================
# Langkah 3: Konfigurasi .env
# ============================================================================
Write-Step "3/6 Mengonfigurasi .env..."
$dbpass = Read-Host "Masukkan password PostgreSQL user 'postgres' (default: password)"
if ([string]::IsNullOrWhiteSpace($dbpass)) { $dbpass = "password" }

$envContent = @"
FLASK_APP=backend/app.py
FLASK_ENV=development
FLASK_DEBUG=1
SECRET_KEY=ekskul-madrasah-secret-key-2026
SESSION_TYPE=filesystem
PERMANENT_SESSION_LIFETIME=86400
DATABASE_URL=postgresql+psycopg2://postgres:$dbpass@localhost:5432/ekskul_madrasah
SQLALCHEMY_TRACK_MODIFICATIONS=False
SQLALCHEMY_ECHO=False
UPLOAD_FOLDER=backend/static/uploads
MAX_CONTENT_LENGTH=16777216
AUDIT_ENABLED=true
"@

Set-Content -Path ".env" -Value $envContent -Encoding UTF8
Write-Ok "File .env telah dibuat."

# ============================================================================
# Langkah 4: Buat database
# ============================================================================
Write-Step "4/6 Membuat database..."
$createDb = psql -U postgres -d postgres -c "CREATE DATABASE ekskul_madrasah;" 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Info "Database mungkin sudah ada, melanjutkan..."
} else {
    Write-Ok "Database 'ekskul_madrasah' dibuat."
}

# ============================================================================
# Langkah 5: Install dependensi & migrasi
# ============================================================================
Write-Step "5/6 Menginstall dependensi Python..."
pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) {
    Write-Err "Gagal install dependensi."
    Read-Host "Tekan Enter untuk keluar"
    exit 1
}
Write-Ok "Dependensi terinstall."

Write-Info "Menjalankan migrasi database (Alembic)..."
$env:FLASK_APP = "backend/app.py"
$env:FLASK_ENV = "development"
$env:PYTHONPATH = (Get-Location).Path

if (-not (Test-Path "migrations\versions")) {
    Write-Info "Inisialisasi Alembic..."
    flask db init
}
# Copy alembic.ini ke folder migrations agar Alembic menemukannya
if (-not (Test-Path "migrations\alembic.ini")) {
    Copy-Item "alembic.ini" "migrations\alembic.ini"
}
flask db migrate -m "Initial migration" 2>$null
flask db upgrade
if ($LASTEXITCODE -ne 0) {
    Write-Err "Gagal migrasi database."
    Read-Host "Tekan Enter untuk keluar"
    exit 1
}
Write-Ok "Migrasi selesai."

Write-Info "Seed data demo..."
python backend/seed.py
if ($LASTEXITCODE -ne 0) {
    Write-Err "Gagal seed data."
    Read-Host "Tekan Enter untuk keluar"
    exit 1
}
Write-Ok "Data demo ditambahkan."

# ============================================================================
# Langkah 6: Jalankan aplikasi
# ============================================================================
Write-Step "6/6 Menjalankan aplikasi Flask..."
Write-Host "`n================================================================================" -ForegroundColor Green
Write-Host "   SETUP SELESAI!" -ForegroundColor Green
Write-Host "   Aplikasi berjalan di: http://localhost:5000" -ForegroundColor Green
Write-Host "   Tekan Ctrl+C untuk menghentikan server." -ForegroundColor Green
Write-Host "================================================================================`n" -ForegroundColor Green

# Buka browser
Start-Process "http://localhost:5000"

# Jalankan Flask
flask run --host=0.0.0.0 --port=5000