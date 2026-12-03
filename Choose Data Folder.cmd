@echo off
rem Find the EXE beside this shortcut before the user picks a data drive.
cd /d "%~dp0"
Robot-Wear-Lab.exe --choose-data-dir
pause
