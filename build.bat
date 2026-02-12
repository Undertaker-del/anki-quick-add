@echo off
echo Installing PyInstaller...
python -m pip install pyinstaller

echo.
echo Building AnkiQuickAdd.exe...
pyinstaller --onefile --noconsole --name "AnkiQuickAdd" --hidden-import=keyboard main.py

echo.
echo Build complete!
echo Output: dist\AnkiQuickAdd.exe
pause
