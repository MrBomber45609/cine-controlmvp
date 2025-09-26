@echo off
echo ========================================
echo   🚀 Inicializando proyecto y subiendo a GitHub
echo ========================================

:: Pide usuario y nombre del repo
set /p GHUSER=MrBomber45609: 
set /p REPO=Nombre del repositorio: 

:: Comprueba que hay git
git --version >nul 2>&1
if errorlevel 1 (
  echo [ERROR] No se encontro Git. Instala Git y vuelve a ejecutar.
  pause
  exit /b
)

:: Inicializa repo
git init

:: Primer commit
git add .
git commit -m "chore: primer commit"

:: Cambia rama a main
git branch -M main

:: Añade remoto
git remote add origin git@github.com:%GHUSER%/%REPO%.git

:: Sube cambios
git push -u origin main

echo ========================================
echo   ✅ Proyecto subido correctamente.
echo ========================================
pause
