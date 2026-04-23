# Setup and Benchmark Script for Indic OCR
# Run this in PowerShell as Administrator

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Indic OCR Setup & Benchmark Script" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Set error action
$ErrorActionPreference = "Stop"

# Get script directory
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$projectDir = Split-Path -Parent $scriptDir
Set-Location $projectDir

Write-Host "Project directory: $projectDir" -ForegroundColor Yellow
Write-Host ""

# Step 1: Create virtual environment if not exists
Write-Host "Step 1: Setting up virtual environment..." -ForegroundColor Green
if (-not (Test-Path "venv")) {
    python -m venv venv
    Write-Host "✓ Virtual environment created" -ForegroundColor Green
} else {
    Write-Host "✓ Virtual environment already exists" -ForegroundColor Green
}

# Activate virtual environment
$venvPython = Join-Path $projectDir "venv\Scripts\python.exe"
$venvPip = Join-Path $projectDir "venv\Scripts\pip.exe"

Write-Host ""
Write-Host "Step 2: Installing dependencies..." -ForegroundColor Green
Write-Host "This may take 10-15 minutes (downloading ~1GB of packages)" -ForegroundColor Yellow

# Install packages one by one with progress
$packages = @(
    "Pillow",
    "numpy",
    "nvidia-ml-py"
)

foreach ($package in $packages) {
    Write-Host "  Installing $package..." -NoNewline
    & $venvPip install $package 2>&1 | Out-Null
    Write-Host " Done" -ForegroundColor Green
}

# Install PaddlePaddle (largest package)
Write-Host "  Installing PaddlePaddle GPU (this will take several minutes)..." -ForegroundColor Yellow
& $venvPip install paddlepaddle-gpu==3.2.1 -i https://www.paddlepaddle.org.cn/packages/stable/cu126/ --timeout 300
if ($LASTEXITCODE -ne 0) {
    Write-Host "  ⚠ PaddlePaddle GPU installation failed, trying CPU version..." -ForegroundColor Yellow
    & $venvPip install paddlepaddle==3.2.1
}

# Install PaddleOCR
Write-Host "  Installing PaddleOCR..." -NoNewline
& $venvPip install paddleocr
Write-Host " Done" -ForegroundColor Green

Write-Host ""
Write-Host "Step 3: Verifying installation..." -ForegroundColor Green
& $venvPython -c "import paddle; print(f'PaddlePaddle: {paddle.__version__}'); print(f'CUDA Available: {paddle.device.cuda.device_count() > 0}')"

Write-Host ""
Write-Host "Step 4: Testing GPU Monitor..." -ForegroundColor Green
& $venvPython scripts\gpu_monitor.py

Write-Host ""
Write-Host "Step 5: Running smoke test..." -ForegroundColor Green
Write-Host "Make sure both backends are running!" -ForegroundColor Yellow
Write-Host "  - GOT-OCR: python scripts\got_ocr_backend.py" -ForegroundColor Cyan
Write-Host "  - PaddleOCR: python scripts\paddleocr_backend.py" -ForegroundColor Cyan
Write-Host ""

# Check if backends are running
$gotHealth = $null
try {
    $gotHealth = Invoke-RestMethod -Uri "http://127.0.0.1:5055/health" -TimeoutSec 5
} catch {}

$paddleHealth = $null
try {
    $paddleHealth = Invoke-RestMethod -Uri "http://127.0.0.1:5057/health" -TimeoutSec 5
} catch {}

if (-not $gotHealth -or -not $paddleHealth) {
    Write-Host "⚠ Warning: One or both backends are not running!" -ForegroundColor Red
    Write-Host "Please start them manually in separate terminals:" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "Terminal 1:" -ForegroundColor Cyan
    Write-Host "  cd $projectDir" -ForegroundColor Gray
    Write-Host "  .\venv\Scripts\python.exe scripts\got_ocr_backend.py" -ForegroundColor Gray
    Write-Host ""
    Write-Host "Terminal 2:" -ForegroundColor Cyan
    Write-Host "  cd $projectDir" -ForegroundColor Gray
    Write-Host "  .\venv\Scripts\python.exe scripts\paddleocr_backend.py" -ForegroundColor Gray
    Write-Host ""
    Write-Host "Then run this script again." -ForegroundColor Yellow
    exit 1
}

Write-Host "✓ Both backends are running!" -ForegroundColor Green
Write-Host ""

# Run smoke test
& $venvPython scripts\test_paddleocr_smoke.py

if ($LASTEXITCODE -eq 0) {
    Write-Host ""
    Write-Host "========================================" -ForegroundColor Green
    Write-Host "Smoke tests passed!" -ForegroundColor Green
    Write-Host "========================================" -ForegroundColor Green
    Write-Host ""
    
    $runBenchmark = Read-Host "Do you want to run the full benchmark now? (y/n)"
    if ($runBenchmark -eq "y" -or $runBenchmark -eq "Y") {
        Write-Host ""
        Write-Host "Step 6: Running full benchmark..." -ForegroundColor Green
        Write-Host "This will take 30-60 minutes to complete 240 tests" -ForegroundColor Yellow
        Write-Host ""
        & $venvPython scripts\benchmark_comparison.py
        
        if ($LASTEXITCODE -eq 0) {
            Write-Host ""
            Write-Host "========================================" -ForegroundColor Green
            Write-Host "Benchmark complete!" -ForegroundColor Green
            Write-Host "========================================" -ForegroundColor Green
            Write-Host ""
            Write-Host "Check the results in: benchmark-results\latest\" -ForegroundColor Cyan
        }
    } else {
        Write-Host ""
        Write-Host "To run the benchmark later, use:" -ForegroundColor Cyan
        Write-Host "  .\venv\Scripts\python.exe scripts\benchmark_comparison.py" -ForegroundColor Gray
    }
} else {
    Write-Host ""
    Write-Host "✗ Smoke tests failed" -ForegroundColor Red
    Write-Host "Please check the error messages above" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "Setup complete!" -ForegroundColor Green
Write-Host ""
