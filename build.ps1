Write-Host "========================================"
Write-Host " Nuitka 빌드 시작"
Write-Host "========================================"
Write-Host ""

$args_list = @(
    "-m", "nuitka",
    "--onefile",
    "--windows-disable-console",
    "--enable-plugin=pyqt5",
    "--include-data-files=adb\adb.exe=adb\adb.exe",
    "--output-filename=lanconf.exe",
    "--output-dir=dist",
    "main.py"
)

& python @args_list

Write-Host ""
if ($LASTEXITCODE -eq 0) {
    Write-Host "[완료] dist\lanconf.exe 생성됨" -ForegroundColor Green
} else {
    Write-Host "[실패] 빌드 오류 발생 - 위 로그 확인" -ForegroundColor Red
}

Write-Host ""
Read-Host "계속하려면 Enter 키를 누르세요"
