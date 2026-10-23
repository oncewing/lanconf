import subprocess
import sys
import os
import time


def _adb_exe():
    # Nuitka onefile: __file__ points to the temp extraction dir at runtime
    base = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, 'adb', 'adb.exe')


def _run(args, timeout=30, log_fn=None):
    if log_fn:
        log_fn(f'  >> adb {" ".join(args)}')
    try:
        r = subprocess.run(
            [_adb_exe()] + args,
            capture_output=True, text=True, timeout=timeout,
            creationflags=subprocess.CREATE_NO_WINDOW
        )
        out = r.stdout + r.stderr
        if log_fn and out.strip():
            log_fn(f'  << {out.strip()}')
        return out
    except subprocess.TimeoutExpired:
        return 'TIMEOUT'
    except FileNotFoundError:
        return 'ADB_NOT_FOUND'


def wait_for_device(timeout=30, log_fn=None):
    """
    Poll 'adb devices' every 2 seconds until a device appears or timeout.
    Returns True on success.
    """
    adb = _adb_exe()
    if not os.path.isfile(adb):
        if log_fn:
            log_fn(f'[오류] adb.exe 없음: {adb}')
        return False

    deadline = time.time() + timeout
    last_log_time = 0

    def _log_interval(remaining):
        if remaining > 30:
            return 10
        elif remaining > 10:
            return 5
        else:
            return 1

    while time.time() < deadline:
        try:
            r = subprocess.run(
                [adb, 'devices'],
                capture_output=True, text=True, timeout=5,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
            lines = [l.strip() for l in r.stdout.splitlines()]
            for line in lines[1:]:
                if line.endswith('device'):
                    return True
            if log_fn:
                remaining = int(deadline - time.time())
                interval = _log_interval(remaining)
                now = time.time()
                if now - last_log_time >= interval:
                    status = ' / '.join(l for l in lines[1:] if l) or '장치 없음'
                    log_fn(f'  대기 중 ({remaining}초 남음) [{status}]')
                    last_log_time = now
        except Exception as e:
            if log_fn:
                log_fn(f'[오류] adb 실행 오류: {e}')
        time.sleep(1)

    return False


def pull_file(remote, local, log_fn=None):
    out = _run(['pull', remote, local], log_fn=log_fn)
    return 'error' not in out.lower() and 'TIMEOUT' not in out


def push_file(local, remote, log_fn=None):
    out = _run(['push', local, remote], log_fn=log_fn)
    return 'error' not in out.lower() and 'TIMEOUT' not in out


def shell(cmd, log_fn=None):
    return _run(['shell', cmd], log_fn=log_fn)
