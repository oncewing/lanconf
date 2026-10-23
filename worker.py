import os
import time
import tempfile
import serial

from PyQt5.QtCore import QThread, pyqtSignal

import at_serial
import adb_ops
import xml_editor

REMOTE_CFG = '/data/mobileap_cfg.xml'
REBOOT_WAIT = 60


class _Base(QThread):
    log = pyqtSignal(str)
    done = pyqtSignal(bool, str)

    def _log(self, msg):
        self.log.emit(msg)

    def run(self):
        try:
            self._run()
        except Exception as e:
            import traceback
            self._log(f'[오류] {traceback.format_exc()}')
            self.done.emit(False, f'예기치 않은 오류: {e}')

    def _open_serial(self):
        try:
            return at_serial.open_port(self.port)
        except serial.SerialException as e:
            self.done.emit(False, f'포트 열기 실패: {e}')
            return None

    def _unlock_and_imei(self, ser):
        at_serial.send_at_logged(ser, 'AT!UNLOCK=2,"W353"', wait=2, log_fn=self._log)
        resp = at_serial.send_at_logged(ser, 'ATI', wait=3, log_fn=self._log)
        imei = at_serial._parse_imei(resp)
        if not imei:
            resp2 = at_serial.send_at_logged(ser, 'AT+CGSN', wait=2, log_fn=self._log)
            imei = at_serial._parse_imei(resp2)
        return imei


class ConnectWorker(_Base):
    connected = pyqtSignal(str)

    def __init__(self, port):
        super().__init__()
        self.port = port

    def _run(self):
        self._log('단말 연결 설정 중 ...')
        ser = self._open_serial()
        if not ser:
            return

        imei = self._unlock_and_imei(ser)
        if not imei:
            ser.close()
            self.done.emit(False, 'IMEI를 읽을 수 없습니다.')
            return

        suffix = imei[-8:]

        need_reboot_cmd = False
        r1 = at_serial.send_at_logged(ser, f'AT$OPENADB=on,Wnet@{suffix}', wait=5, log_fn=self._log)
        if at_serial.openadb_success(r1):
            need_reboot_cmd = at_serial.openadb_already_on(r1)
        else:
            r2 = at_serial.send_at_logged(ser, f'AT$OPENADB=on,W-net{suffix}', wait=5, log_fn=self._log)
            if not at_serial.openadb_success(r2) and 'Authentication failed' in r2:
                ser.close()
                self.done.emit(False, 'ADB 활성화 실패 (인증 오류)')
                return
            need_reboot_cmd = True  # W-net 성공 시 항상 AT+CFUN=1,1 으로 재부팅

        self._log('단말 연결 설정을 완료하기 위해 재부팅 합니다.')
        if need_reboot_cmd:
            self._log('  (AT+CFUN=1,1 으로 재부팅 유도)')
            at_serial.send_at_logged(ser, 'AT+CFUN=1,1', wait=3, log_fn=self._log)
        ser.close()
        time.sleep(5)
        self._log('단말 재부팅 중 ...')
        ok = adb_ops.wait_for_device(timeout=REBOOT_WAIT, log_fn=self._log)
        if not ok:
            self.done.emit(False, f'단말이 {REBOOT_WAIT}초 내에 연결되지 않았습니다.')
            return

        self._log('단말 연결 확인')
        self.connected.emit(suffix)
        self.done.emit(True, '연결 완료')


class ReadWorker(_Base):
    config_read = pyqtSignal(dict)

    def __init__(self):
        super().__init__()

    def _run(self):
        self._log('설정 읽는 중 ...')
        with tempfile.TemporaryDirectory() as tmpdir:
            local = os.path.join(tmpdir, 'mobileap_cfg.xml')
            if not adb_ops.pull_file(REMOTE_CFG, local, log_fn=self._log):
                self.done.emit(False, '설정 파일 읽기 실패')
                return
            data, err = xml_editor.read_config(local)
            if data is None:
                self.done.emit(False, err)
                return
            self._log(f'  게이트웨이 IP : {data["gw_ip"]}')
            self._log(f'  서브넷 마스크 : {data["subnet"]}')
            self._log(f'  DHCP 서버    : {"ON" if data["dhcp_enabled"] else "OFF"}')
            self._log(f'  DHCP 시작 IP : {data["dhcp_start"]}')
            self._log(f'  DHCP 종료 IP : {data["dhcp_end"]}')
            self.config_read.emit(data)
            self.done.emit(True, '설정 읽기 완료')


class WriteWorker(_Base):
    def __init__(self, gw_ip, subnet, dhcp_enabled, dhcp_start, dhcp_end):
        super().__init__()
        self.gw_ip = gw_ip
        self.subnet = subnet
        self.dhcp_enabled = dhcp_enabled
        self.dhcp_start = dhcp_start
        self.dhcp_end = dhcp_end

    def _run(self):
        self._log('설정 저장 중 ...')
        with tempfile.TemporaryDirectory() as tmpdir:
            local = os.path.join(tmpdir, 'mobileap_cfg.xml')
            if not adb_ops.pull_file(REMOTE_CFG, local, log_fn=self._log):
                self.done.emit(False, '설정 파일 읽기 실패')
                return
            ok, err = xml_editor.modify_config(
                local, self.gw_ip, self.subnet,
                self.dhcp_enabled, self.dhcp_start, self.dhcp_end
            )
            if not ok:
                self.done.emit(False, err)
                return
            if not adb_ops.push_file(local, REMOTE_CFG, log_fn=self._log):
                self.done.emit(False, '설정 파일 저장 실패')
                return
        adb_ops.shell('sync', log_fn=self._log)
        self.done.emit(True, '설정 저장 완료')


class RebootWorker(_Base):
    def __init__(self, port, suffix):
        super().__init__()
        self.port = port
        self.suffix = suffix

    def _run(self):
        self._log('단말 재부팅 중 ...')
        ser = self._open_serial()
        if not ser:
            return
        imei = self._unlock_and_imei(ser)
        sfx = (imei[-8:] if imei else self.suffix)
        r1 = at_serial.send_at_logged(ser, f'AT$OPENADB=off,Wnet@{sfx}', wait=5, log_fn=self._log)
        if not at_serial.closeadb_success(r1):
            at_serial.send_at_logged(ser, f'AT$OPENADB=off,W-net{sfx}', wait=5, log_fn=self._log)
        at_serial.send_at_logged(ser, 'AT+CFUN=1,1', wait=3, log_fn=self._log)
        ser.close()
        self.done.emit(True, '재부팅 명령을 전송했습니다.')


class DisconnectWorker(_Base):
    def __init__(self, port, suffix):
        super().__init__()
        self.port = port
        self.suffix = suffix

    def _run(self):
        self._log('연결 해제 중 ...')
        ser = self._open_serial()
        if not ser:
            return
        imei = self._unlock_and_imei(ser)
        sfx = (imei[-8:] if imei else self.suffix)
        r1 = at_serial.send_at_logged(ser, f'AT$OPENADB=off,Wnet@{sfx}', wait=5, log_fn=self._log)
        if at_serial.closeadb_success(r1):
            ser.close()
            self.done.emit(True, '연결 해제 완료')
            return
        r2 = at_serial.send_at_logged(ser, f'AT$OPENADB=off,W-net{sfx}', wait=5, log_fn=self._log)
        ser.close()
        if at_serial.closeadb_success(r2):
            self.done.emit(True, '연결 해제 완료')
        else:
            self.done.emit(False, '연결 해제 실패')
