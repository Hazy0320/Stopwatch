@echo off
chcp 65001 >nul
echo === install.exe / stopwatch.exe をビルドします ===
where python >nul 2>nul
if errorlevel 1 (
  echo Python が見つかりません。https://www.python.org/ からインストールしてください。
  pause
  exit /b 1
)
python -m pip install --upgrade pyinstaller
python -m PyInstaller --onefile --console --name install install.py
python -m PyInstaller --onefile --console --name stopwatch stopwatch.py
echo.
echo 完了: dist フォルダに install.exe と stopwatch.exe ができました。
pause
