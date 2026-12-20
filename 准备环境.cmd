@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
set "PY=%USERPROFILE%\anaconda3\python.exe"
if not exist "%PY%" set "PY=python"
"%PY%" -m pip install -r requirements.txt
if errorlevel 1 goto failed
"%PY%" -B "源码\晨序\setup_tools.py"
if errorlevel 1 goto failed
echo 准备完成，请双击「导入课表.cmd」。
pause
exit /b 0
:failed
echo 准备失败，请先安装 Windows 版 Python 3.10 或以上版本，并勾选 Add Python to PATH。
pause
exit /b 1
