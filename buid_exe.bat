@echo off
setlocal
cd /d %~dp0
py -m pip install --upgrade -r requirements.txt pyinstaller
if errorlevel 1 goto error
py -m PyInstaller --noconfirm --clean --onedir --name pacman --add-data "sonidos;sonidos" pacman_pygame.py
echo EXE creados en dist\pacman. Copia cada carpeta completa.
pause
exit /b 0
:error
echo Error durante la compilacion.
pause
exit /b 1
