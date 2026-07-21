# ============================================================
# MedIntel AI — Windows installation script (Python 3.12)
# Run from the backend/ directory:
#   cd backend
#   .\install.ps1
# ============================================================

$ErrorActionPreference = "Stop"

Write-Host ""
Write-Host "=== MedIntel AI — Dependency Installer ===" -ForegroundColor Cyan
Write-Host "Python: $(python --version)"
Write-Host ""

# Step 1: Upgrade pip to ensure latest wheel resolution
Write-Host "[1/3] Upgrading pip, setuptools, wheel..." -ForegroundColor Yellow
python -m pip install --upgrade pip setuptools wheel

# Step 2: PyTorch CPU (must use the official PyTorch wheel index)
#         Without --index-url pip resolves to a 2 GB CUDA build from PyPI.
Write-Host ""
Write-Host "[2/3] Installing PyTorch 2.5.1 (CPU-only) from PyTorch wheel index..." -ForegroundColor Yellow
pip install torch==2.5.1 --index-url https://download.pytorch.org/whl/cpu

# Step 3: All other dependencies (chromadb 1.x ships pre-built Rust wheels)
Write-Host ""
Write-Host "[3/3] Installing remaining dependencies from requirements.txt..." -ForegroundColor Yellow
pip install -r requirements.txt

Write-Host ""
Write-Host "Installation complete!" -ForegroundColor Green
Write-Host "Start the server with:  uvicorn app.main:app --reload --host 0.0.0.0 --port 8000"
Write-Host ""
