@echo off
python -m nuitka --onefile --windows-disable-console --enable-plugin=pyqt5 --include-data-dir=adb=adb --output-filename=lanconf.exe --output-dir=dist main.py
echo.
pause
