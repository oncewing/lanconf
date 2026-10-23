import serial
import serial.tools.list_ports
import time
import re


def list_ports():
    return [p.device for p in serial.tools.list_ports.comports()]


def open_port(port, baudrate=115200, timeout=1):
    ser = serial.Serial(port, baudrate=baudrate, timeout=timeout)
    ser.flushInput()
    return ser


def send_at(ser, cmd, wait=3):
    """Send AT command and return response (waits up to `wait` seconds for OK/ERROR)."""
    ser.flushInput()
    ser.write((cmd + '\r\n').encode())
    response = ''
    deadline = time.time() + wait
    while time.time() < deadline:
        if ser.in_waiting:
            chunk = ser.read(ser.in_waiting).decode(errors='ignore')
            response += chunk
            if 'OK' in response or 'ERROR' in response or '$OPENADB' in response:
                break
        time.sleep(0.05)
    return response


def openadb_success(resp):
    """$OPENADB:ON 또는 $OPENADB:Already ON 성공 여부."""
    import re
    return bool(re.search(r'\$OPENADB\s*:\s*(Already\s+)?ON\b', resp, re.IGNORECASE))


def openadb_already_on(resp):
    """$OPENADB:Already ON — 이미 활성화 상태(자동 재부팅 없음)."""
    import re
    return bool(re.search(r'\$OPENADB\s*:\s*Already\s+ON\b', resp, re.IGNORECASE))


def closeadb_success(resp):
    """$OPENADB:OFF 또는 $OPENADB:Already OFF 성공 여부."""
    import re
    return bool(re.search(r'\$OPENADB\s*:\s*(Already\s+)?OFF\b', resp, re.IGNORECASE))


def send_at_logged(ser, cmd, wait=3, log_fn=None):
    if log_fn:
        log_fn(f'  >> {cmd}')
    resp = send_at(ser, cmd, wait)
    if log_fn and resp.strip():
        log_fn(f'  << {resp.strip()}')
    return resp


def _parse_imei(text):
    """Extract 15-digit IMEI from any AT response string."""
    match = re.search(r'IMEI[:\s]+(\d{15})', text, re.IGNORECASE)
    if match:
        return match.group(1)
    match2 = re.search(r'(\d{15})', text)
    if match2:
        return match2.group(1)
    return None


def get_imei(ser):
    """Extract IMEI via ATI (fallback: AT+CGSN)."""
    resp = send_at(ser, 'ATI', wait=3)
    imei = _parse_imei(resp)
    if imei:
        return imei
    resp2 = send_at(ser, 'AT+CGSN', wait=2)
    return _parse_imei(resp2)


def unlock(ser):
    return send_at(ser, 'AT!UNLOCK=2,"W353"', wait=2)


def open_adb(ser, imei_suffix):
    resp = send_at(ser, f'AT$OPENADB=on,Wnet@{imei_suffix}', wait=5)
    if openadb_success(resp):
        return True
    resp2 = send_at(ser, f'AT$OPENADB=on,W-net{imei_suffix}', wait=5)
    return openadb_success(resp2)


def close_adb(ser, imei_suffix):
    resp = send_at(ser, f'AT$OPENADB=off,Wnet@{imei_suffix}', wait=5)
    if closeadb_success(resp):
        return True
    resp2 = send_at(ser, f'AT$OPENADB=off,W-net{imei_suffix}', wait=5)
    return closeadb_success(resp2)
