# IoT 단말 LAN 설정 앱

## 개요
IoT 단말(WD-L700L)의 LAN 설정을 PC에서 변경하는 PyQt5 데스크톱 앱.
AT 커맨드로 ADB를 활성화 → adb로 설정 파일 수정 → ADB 비활성화 순서로 동작.

---

## 파일 구조

```
lanconf/
├── main.py          # 진입점, QApplication
├── ui_main.py       # PyQt5 메인 윈도우 UI
├── worker.py        # 백그라운드 QThread 워커들
├── at_serial.py     # 시리얼 AT 커맨드 통신
├── adb_ops.py       # ADB 명령 래퍼
├── xml_editor.py    # mobileap_cfg.xml 읽기/쓰기
├── requirements.txt
├── build.ps1        # Nuitka 빌드 스크립트 (PowerShell)
└── adb\
    └── adb.exe      ← 별도 배치 필요 (Platform Tools에서 복사)
```

---

## 단말 정보

| 항목 | 값 |
|------|----|
| 제조사 | WOORINET |
| 모델 | WD-L700L |
| ATI 응답 형식 | `IMEI: 358645070543343` |
| 설정 파일 경로 | `/data/mobileap_cfg.xml` |

---

## AT 커맨드 흐름

### ADB 활성화
```
AT!UNLOCK=2,"W353"
ATI                              → IMEI 추출 (뒤 8자리 = suffix)
AT$OPENADB=on,Wnet@{suffix}     → $OPENADB:ON 또는 Already ON 포함 시 성공
  실패 시 →
AT$OPENADB=on,W-net{suffix}     → 동일 판단
  응답 없음(재부팅 시작) →        Authentication failed 없으면 성공으로 간주
  Authentication failed 포함 →   오류 처리
```

### ADB 비활성화
```
AT!UNLOCK=2,"W353"
ATI                              → IMEI 재추출
AT$OPENADB=off,Wnet@{suffix}    → $OPENADB:OFF 또는 Already OFF 포함 시 성공
  실패 시 →
AT$OPENADB=off,W-net{suffix}
```

### 재부팅
```
AT$OPENADB=off,...               → ADB 비활성화 먼저
AT+CFUN=1,1                      → 단말 재부팅
```

- ADB 활성화 후 단말 자동 재부팅 발생
- `adb devices` 2초 폴링으로 연결 감지 (최대 30초)
- 재부팅 전 5초 대기

---

## 성공 판단 정규식

| 동작 | 패턴 |
|------|------|
| ADB ON 성공 | `\$OPENADB\s*:\s*(Already\s+)?ON\b` |
| ADB OFF 성공 | `\$OPENADB\s*:\s*(Already\s+)?OFF\b` |

---

## 설정 파일 XML 태그 (`/data/mobileap_cfg.xml`)

| 태그 | 역할 |
|------|------|
| `<APIPAddr>` | 게이트웨이 IP |
| `<SubNetMask>` | 서브넷 마스크 |
| `<EnableDHCPServer>` | DHCP 서버 on/off (1=on, 0=off) |
| `<StartIP>` | DHCP 시작 IP |
| `<EndIP>` | DHCP 종료 IP |

---

## UI 상태 흐름

```
[연결 안됨]
    ↓ 연결 버튼
[처리 중] → AT 커맨드 → 재부팅 대기 → ADB 연결 확인
    ↓ 성공
[연결됨]  → 현재 설정 읽기 / 설정 쓰기 / 연결 해제 / 종료
    ↓ 설정 쓰기 완료
[재부팅 팝업] → 예: AT$OPENADB=off → AT+CFUN=1,1 → [연결 안됨]
               아니오: [연결됨] 유지
```

---

## 워커 클래스 (worker.py)

| 클래스 | 역할 |
|--------|------|
| `ConnectWorker` | AT 커맨드 ADB 활성화 + 재부팅 대기 |
| `ReadWorker` | adb pull → XML 파싱 → UI 반영 |
| `WriteWorker` | adb pull → XML 수정 → adb push → sync |
| `DisconnectWorker` | AT 커맨드 ADB 비활성화 |
| `RebootWorker` | AT$OPENADB=off → AT+CFUN=1,1 |

---

## 종료 처리

- **미연결 상태**: 즉시 종료
- **연결 상태**: "단말 연결을 종료 합니다. 잠시만 기다려 주세요..." 팝업 표시
  - DisconnectWorker 실행
  - 최소 3초 표시
  - 완료 + 3초 경과 시 종료
  - 최대 10초 후 강제 종료
- 종료 버튼(UI 하단)과 창 닫기(X) 동일 동작

---

## 빌드 (Nuitka)

### 사전 준비

1. `adb\adb.exe` 배치 (Android Platform Tools에서 복사)
2. 의존성 설치:
```
pip install -r requirements.txt
pip install nuitka
```

### 빌드 명령

```powershell
# PowerShell — 실행 정책 오류 시 앞에 추가
# Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass

python -m nuitka --onefile --windows-disable-console --enable-plugin=pyqt5 "--include-data-files=adb/adb.exe=adb/adb.exe" --output-filename=lanconf.exe --output-dir=dist main.py
```

> **주의**: `--include-data-files` 경로는 슬래시(`/`) 사용. 백슬래시는 Bash/PowerShell에서 이스케이프되어 오동작함.

빌드 완료 후 `dist\lanconf.exe` 생성.

- `--onefile`: 단일 exe 배포
- `--include-data-files`: adb.exe 번들 포함 (`--include-data-dir` 아님)
- `_adb_exe()`에서 `os.path.dirname(os.path.abspath(__file__))` 사용 (Nuitka 호환)
- MinGW64 컴파일러 자동 다운로드 (최초 1회, 수 분 소요)

---

## 의존성

```
PyQt5>=5.15
pyserial>=3.5
nuitka          # 빌드 시만 필요
```

---

## 주요 결정 사항

- `adb wait-for-device` 대신 `adb devices` 폴링 채택 (즉시 종료 버그 우회)
- AT 응답 성공 판단: 정규식으로 `$OPENADB:ON/OFF` 정확 매칭 (`Authentication` 오탐 방지)
- `Authentication failed` 없고 응답 없으면 재부팅 시작으로 간주 (성공 처리)
- 설정 쓰기 후 `adb shell sync` 호출하여 디스크 반영 보장
- DHCP 비활성화 상태에서도 시작/종료 IP 편집 가능
- 로그에 AT 커맨드/adb 명령 원문 미표시, 진행 상태 메시지만 표시
- Nuitka 빌드 시 `--include-data-dir` 미동작 → `--include-data-files` 사용
