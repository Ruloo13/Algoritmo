# Script de Inicio Rápido - Quick Start
# ======================================
# Este script configura el entorno e instala dependencias

Write-Host ""
Write-Host "=========================================" -ForegroundColor Cyan
Write-Host "  CLASIFICADOR DE COMPORTAMIENTO ANIMAL" -ForegroundColor Cyan
Write-Host "  Setup e Instalación" -ForegroundColor Cyan
Write-Host "=========================================" -ForegroundColor Cyan
Write-Host ""

# Verificar Python
Write-Host "[1/5] Verificando Python..." -ForegroundColor Yellow
$pythonVersion = python --version 2>&1
if ($LASTEXITCODE -eq 0) {
    Write-Host "  ✓ Python encontrado: $pythonVersion" -ForegroundColor Green
} else {
    Write-Host "  ✗ Python no encontrado. Por favor instala Python 3.8+" -ForegroundColor Red
    exit 1
}

# Crear entorno virtual
Write-Host ""
Write-Host "[2/5] Creando entorno virtual..." -ForegroundColor Yellow
if (Test-Path "venv") {
    Write-Host "  ℹ Entorno virtual ya existe" -ForegroundColor Gray
} else {
    python -m venv venv
    Write-Host "  ✓ Entorno virtual creado" -ForegroundColor Green
}

# Activar entorno virtual
Write-Host ""
Write-Host "[3/5] Activando entorno virtual..." -ForegroundColor Yellow
& ".\venv\Scripts\Activate.ps1"
Write-Host "  ✓ Entorno activado" -ForegroundColor Green

# Instalar dependencias
Write-Host ""
Write-Host "[4/5] Instalando dependencias..." -ForegroundColor Yellow
pip install --upgrade pip --quiet
pip install -r requirements.txt --quiet
Write-Host "  ✓ Dependencias instaladas" -ForegroundColor Green

# Generar datos de ejemplo
Write-Host ""
Write-Host "[5/5] Generando datos de ejemplo..." -ForegroundColor Yellow
python generate_sample_data.py
Write-Host "  ✓ Datos de ejemplo generados" -ForegroundColor Green

# Resumen
Write-Host ""
Write-Host "=========================================" -ForegroundColor Cyan
Write-Host "  ✓ SETUP COMPLETADO" -ForegroundColor Green
Write-Host "=========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Próximos pasos:" -ForegroundColor White
Write-Host ""
Write-Host "1. Probar con datos de ejemplo:" -ForegroundColor Yellow
Write-Host "   python main.py data/raw/ejemplo_animal_001.csv" -ForegroundColor Gray
Write-Host ""
Write-Host "2. Procesar tus propios datos:" -ForegroundColor Yellow
Write-Host "   python main.py data/raw/TU_ARCHIVO.csv" -ForegroundColor Gray
Write-Host ""
Write-Host "3. Ver ayuda:" -ForegroundColor Yellow
Write-Host "   python main.py --help" -ForegroundColor Gray
Write-Host ""
Write-Host "4. Leer documentación:" -ForegroundColor Yellow
Write-Host "   README.md" -ForegroundColor Gray
Write-Host ""
Write-Host "Entorno virtual activado. Para desactivar ejecuta: deactivate" -ForegroundColor Cyan
Write-Host ""
