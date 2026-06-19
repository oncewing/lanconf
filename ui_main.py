from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QComboBox, QPushButton,
    QCheckBox, QTextEdit, QGroupBox, QGridLayout,
    QMessageBox, QSizePolicy, QApplication, QDialog
)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QFont

import at_serial
from worker import ConnectWorker, ReadWorker, WriteWorker, DisconnectWorker, RebootWorker


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('IoT 단말 LAN 설정')
        self.setMinimumWidth(500)
        self._worker = None
        self._suffix = None
        self._build_ui()
        self._set_state('disconnected')

    # ── UI 구성 ───────────────────────────────────────────────────────────

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setSpacing(10)
        root.setContentsMargins(14, 14, 14, 14)

        # COM 포트
        port_group = QGroupBox('시리얼 포트')
        pg = QHBoxLayout(port_group)
        self.port_combo = QComboBox()
        self.port_combo.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        btn_refresh = QPushButton('새로고침')
        btn_refresh.setFixedWidth(80)
        btn_refresh.clicked.connect(self._refresh_ports)
        pg.addWidget(self.port_combo)
        pg.addWidget(btn_refresh)
        root.addWidget(port_group)
        self._refresh_ports()

        # 연결 버튼 행
        conn_row = QHBoxLayout()
        self.btn_connect = QPushButton('연결')
        self.btn_connect.setFixedHeight(34)
        self.btn_connect.clicked.connect(self._on_connect)

        self.btn_disconnect = QPushButton('연결 해제')
        self.btn_disconnect.setFixedHeight(34)
        self.btn_disconnect.clicked.connect(self._on_disconnect)

        self.lbl_status = QLabel('● 연결 안됨')
        self.lbl_status.setFixedWidth(110)

        conn_row.addWidget(self.btn_connect)
        conn_row.addWidget(self.btn_disconnect)
        conn_row.addStretch()
        conn_row.addWidget(self.lbl_status)
        root.addLayout(conn_row)

        # 네트워크 설정
        net_group = QGroupBox('네트워크 설정')
        grid = QGridLayout(net_group)
        grid.setColumnStretch(1, 1)

        def row(label, widget, r):
            grid.addWidget(QLabel(label), r, 0)
            grid.addWidget(widget, r, 1)

        self.gw_edit = QLineEdit()
        self.gw_edit.setPlaceholderText('예: 192.168.1.1')
        row('게이트웨이 IP', self.gw_edit, 0)

        self.subnet_edit = QLineEdit()
        self.subnet_edit.setPlaceholderText('예: 255.255.255.0')
        row('서브넷 마스크', self.subnet_edit, 1)

        self.dhcp_check = QCheckBox('DHCP 서버 활성화')
        self.dhcp_check.setChecked(True)
        grid.addWidget(self.dhcp_check, 2, 0, 1, 2)

        self.dhcp_start_edit = QLineEdit()
        self.dhcp_start_edit.setPlaceholderText('예: 192.168.1.100')
        row('DHCP 시작 IP', self.dhcp_start_edit, 3)

        self.dhcp_end_edit = QLineEdit()
        self.dhcp_end_edit.setPlaceholderText('예: 192.168.1.200')
        row('DHCP 종료 IP', self.dhcp_end_edit, 4)

        root.addWidget(net_group)

        # 읽기 / 쓰기 버튼
        rw_row = QHBoxLayout()
        self.btn_read = QPushButton('현재 설정 읽기')
        self.btn_read.setFixedHeight(34)
        self.btn_read.clicked.connect(self._on_read)

        self.btn_write = QPushButton('설정 쓰기')
        self.btn_write.setFixedHeight(34)
        bold = QFont()
        bold.setBold(True)
        self.btn_write.setFont(bold)
        self.btn_write.clicked.connect(self._on_write)

        rw_row.addWidget(self.btn_read)
        rw_row.addWidget(self.btn_write)
        root.addLayout(rw_row)

        # 로그
        log_group = QGroupBox('진행 상태')
        lg = QVBoxLayout(log_group)
        self.log_edit = QTextEdit()
        self.log_edit.setReadOnly(True)
        self.log_edit.setFont(QFont('Consolas', 9))
        self.log_edit.setMinimumHeight(240)
        lg.addWidget(self.log_edit)
        root.addWidget(log_group)

        # 종료 버튼
        self.btn_exit = QPushButton('종료')
        self.btn_exit.setFixedHeight(34)
        self.btn_exit.clicked.connect(self.close)
        root.addWidget(self.btn_exit)

    # ── 상태 관리 ─────────────────────────────────────────────────────────

    def _set_state(self, state):
        if state == 'disconnected':
            self.btn_connect.setEnabled(True)
            self.btn_disconnect.setEnabled(False)
            self.btn_read.setEnabled(False)
            self.btn_write.setEnabled(False)
            self.btn_exit.setEnabled(True)
            self.lbl_status.setText('● 연결 안됨')
            self.lbl_status.setStyleSheet('color: gray')
        elif state == 'busy':
            self.btn_connect.setEnabled(False)
            self.btn_disconnect.setEnabled(False)
            self.btn_read.setEnabled(False)
            self.btn_write.setEnabled(False)
            self.btn_exit.setEnabled(False)
            self.lbl_status.setText('◌ 처리 중...')
            self.lbl_status.setStyleSheet('color: orange')
        elif state == 'connected':
            self.btn_connect.setEnabled(False)
            self.btn_disconnect.setEnabled(True)
            self.btn_read.setEnabled(True)
            self.btn_write.setEnabled(True)
            self.btn_exit.setEnabled(True)
            self.lbl_status.setText('● 연결됨')
            self.lbl_status.setStyleSheet('color: green')

    def _log(self, msg):
        self.log_edit.append(msg)

    def _refresh_ports(self):
        self.port_combo.clear()
        ports = at_serial.list_ports()
        self.port_combo.addItems(ports if ports else ['(포트 없음)'])

    def _current_port(self):
        port = self.port_combo.currentText()
        if port == '(포트 없음)':
            QMessageBox.warning(self, '오류', '시리얼 포트를 선택하세요.')
            return None
        return port

    # ── 버튼 핸들러 ───────────────────────────────────────────────────────

    def _on_connect(self):
        port = self._current_port()
        if not port:
            return
        self.log_edit.clear()
        self._set_state('busy')
        self._worker = ConnectWorker(port)
        self._worker.log.connect(self._log)
        self._worker.connected.connect(self._on_adb_connected)
        self._worker.done.connect(self._on_connect_done)
        self._worker.start()

    def _on_adb_connected(self, suffix):
        self._suffix = suffix

    def _on_connect_done(self, success, msg):
        self._log(f'{"[완료]" if success else "[실패]"} {msg}')
        if success:
            self._set_state('connected')
        else:
            self._set_state('disconnected')
            QMessageBox.critical(self, '연결 실패', msg)

    def _on_disconnect(self):
        port = self._current_port()
        if not port:
            return
        self._set_state('busy')
        self._log('')
        self._worker = DisconnectWorker(port, self._suffix or '')
        self._worker.log.connect(self._log)
        self._worker.done.connect(self._on_disconnect_done)
        self._worker.start()

    def _on_disconnect_done(self, success, msg):
        self._set_state('disconnected')
        self._suffix = None
        self._log(f'{"[완료]" if success else "[실패]"} {msg}')
        if not success:
            QMessageBox.warning(self, '경고', msg)

    def _on_read(self):
        self._set_state('busy')
        self._log('')
        self._worker = ReadWorker()
        self._worker.log.connect(self._log)
        self._worker.config_read.connect(self._apply_config_to_ui)
        self._worker.done.connect(self._on_rw_done)
        self._worker.start()

    def _apply_config_to_ui(self, data):
        self.gw_edit.setText(data['gw_ip'])
        self.subnet_edit.setText(data['subnet'])
        self.dhcp_check.setChecked(data['dhcp_enabled'])
        self.dhcp_start_edit.setText(data['dhcp_start'])
        self.dhcp_end_edit.setText(data['dhcp_end'])

    def _on_write(self):
        gw = self.gw_edit.text().strip()
        subnet = self.subnet_edit.text().strip()
        dhcp_on = self.dhcp_check.isChecked()
        dhcp_start = self.dhcp_start_edit.text().strip()
        dhcp_end = self.dhcp_end_edit.text().strip()

        if not gw or not subnet:
            QMessageBox.warning(self, '입력 오류', '게이트웨이 IP와 서브넷 마스크를 입력하세요.')
            return

        self._set_state('busy')
        self._log('')
        self._worker = WriteWorker(gw, subnet, dhcp_on, dhcp_start, dhcp_end)
        self._worker.log.connect(self._log)
        self._worker.done.connect(self._on_rw_done)
        self._worker.start()

    def _on_rw_done(self, success, msg):
        self._set_state('connected')
        self._log(f'{"[완료]" if success else "[실패]"} {msg}')
        if not success:
            QMessageBox.critical(self, '오류', msg)
        elif self._worker.__class__.__name__ == 'WriteWorker':
            reply = QMessageBox.question(
                self, '재부팅',
                '설정 쓰기가 완료되었습니다.\n재부팅 후 설정이 적용됩니다.\n\n지금 재부팅 하시겠습니까?',
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No
            )
            if reply == QMessageBox.Yes:
                self._do_reboot()
        else:
            QMessageBox.information(self, '완료', msg)

    def _do_reboot(self):
        self._set_state('busy')
        self._log('')
        self._worker = RebootWorker(self.port_combo.currentText(), self._suffix or '')
        self._worker.log.connect(self._log)
        self._worker.done.connect(self._on_reboot_done)
        self._worker.start()

    def _on_reboot_done(self, success, msg):
        self._log(f'[완료] {msg}')
        self._set_state('disconnected')
        self._suffix = None
        QMessageBox.information(self, '재부팅', '재부팅 명령을 전송했습니다.\n연결이 해제됩니다.')

    # ── 종료 처리 ─────────────────────────────────────────────────────────

    def closeEvent(self, event):
        if self._suffix is None:
            event.accept()
            return

        event.ignore()
        self._start_exit_sequence()

    def _start_exit_sequence(self):
        # 팝업 표시
        self._exit_popup = QMessageBox(self)
        self._exit_popup.setWindowTitle('종료')
        self._exit_popup.setText('단말 연결을 종료 합니다.\n잠시만 기다려 주세요...')
        self._exit_popup.setStandardButtons(QMessageBox.NoButton)
        self._exit_popup.show()

        self._exit_min_elapsed = False   # 최소 3초 경과 여부
        self._exit_worker_done = False   # 워커 완료 여부

        # 최소 3초 타이머
        self._exit_min_timer = QTimer(self)
        self._exit_min_timer.setSingleShot(True)
        self._exit_min_timer.timeout.connect(self._on_exit_min_elapsed)
        self._exit_min_timer.start(3000)

        # 최대 10초 타이머
        self._exit_max_timer = QTimer(self)
        self._exit_max_timer.setSingleShot(True)
        self._exit_max_timer.timeout.connect(self._do_quit)
        self._exit_max_timer.start(10000)

        # 연결 해제 워커
        port = self.port_combo.currentText()
        self._close_worker = DisconnectWorker(port, self._suffix)
        self._close_worker.done.connect(self._on_exit_worker_done)
        self._close_worker.start()

    def _on_exit_min_elapsed(self):
        self._exit_min_elapsed = True
        if self._exit_worker_done:
            self._do_quit()

    def _on_exit_worker_done(self, success, msg):
        self._exit_worker_done = True
        self._exit_max_timer.stop()
        if self._exit_min_elapsed:
            self._do_quit()

    def _do_quit(self):
        self._exit_popup.close()
        QApplication.quit()
