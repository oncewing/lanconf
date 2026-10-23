@echo off
python -m nuitka --onefile --windows-disable-console --enable-plugin=pyqt5 "--include-data-files=adb/adb.exe=adb/adb.exe" --output-filename=lanconf.exe --output-dir=dist main.py
echo.
pause
