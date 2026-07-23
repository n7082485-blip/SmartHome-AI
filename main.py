import sys

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QCloseEvent, QPixmap
from PySide6.QtWidgets import (
    QApplication, QFrame, QHBoxLayout, QLabel, QListWidget, QMainWindow,
    QMessageBox, QPushButton, QVBoxLayout, QWidget,
)

from config import APP_NAME, APP_VERSION, ROOMS
from device import SmartHome
from styles import APP_STYLE
from vision import VisionWorker


class RoomCard(QFrame):
    def __init__(self, room):
        super().__init__()
        self.setObjectName("RoomCard")
        self.setMinimumHeight(92)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 13, 16, 13)
        title = QLabel(room)
        title.setObjectName("SectionTitle")
        self.status = QLabel("灯光已关闭")
        self.status.setObjectName("Muted")
        layout.addWidget(title)
        layout.addStretch()
        layout.addWidget(self.status)

    def set_state(self, enabled, active=False):
        self.status.setText("灯光已开启" if enabled else "灯光已关闭")
        accent = "#2BCDFB" if active else "#25324A"
        self.setStyleSheet(f"QFrame#RoomCard {{ background:#121A2B; border:1px solid {accent}; border-radius:16px; }}")


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.home = SmartHome()
        self.worker = None
        self.last_room = "未选择"
        self.setWindowTitle(f"{APP_NAME} · {APP_VERSION}")
        self.resize(1360, 820)
        self.setMinimumSize(1120, 700)
        self._build_ui()
        self._refresh_rooms()
        QTimer.singleShot(250, self.start_camera)

    def _build_ui(self):
        root = QWidget()
        self.setCentralWidget(root)
        page = QVBoxLayout(root)
        page.setContentsMargins(24, 20, 24, 24)
        page.setSpacing(18)

        top = QFrame(objectName="TopBar")
        top_layout = QHBoxLayout(top)
        top_layout.setContentsMargins(20, 14, 20, 14)
        title_box = QVBoxLayout()
        title = QLabel("SmartHome AI")
        title.setObjectName("AppTitle")
        subtitle = QLabel("非接触式空间手势控制中心")
        subtitle.setObjectName("Subtitle")
        title_box.addWidget(title)
        title_box.addWidget(subtitle)
        top_layout.addLayout(title_box)
        top_layout.addStretch()
        self.camera_badge = QLabel("● 摄像头启动中")
        self.camera_badge.setStyleSheet("color:#F5B942; font-weight:600;")
        self.camera_button = QPushButton("停止摄像头")
        self.camera_button.setObjectName("Primary")
        self.camera_button.clicked.connect(self.toggle_camera)
        top_layout.addWidget(self.camera_badge)
        top_layout.addSpacing(12)
        top_layout.addWidget(self.camera_button)
        page.addWidget(top)

        body = QHBoxLayout()
        body.setSpacing(18)
        video_panel = QFrame(objectName="Panel")
        video_layout = QVBoxLayout(video_panel)
        video_layout.setContentsMargins(16, 16, 16, 16)
        video_header = QHBoxLayout()
        video_title = QLabel("实时视觉画面")
        video_title.setObjectName("SectionTitle")
        hint = QLabel("左 / 中 / 右区域分别对应客厅、卧室、厨房")
        hint.setObjectName("Muted")
        video_header.addWidget(video_title)
        video_header.addStretch()
        video_header.addWidget(hint)
        self.video = QLabel("正在连接摄像头…")
        self.video.setObjectName("Video")
        self.video.setAlignment(Qt.AlignCenter)
        self.video.setMinimumSize(700, 480)
        video_layout.addLayout(video_header)
        video_layout.addWidget(self.video, 1)
        body.addWidget(video_panel, 7)

        side = QVBoxLayout()
        side.setSpacing(14)
        state_panel = QFrame(objectName="Panel")
        state_layout = QVBoxLayout(state_panel)
        state_layout.setContentsMargins(18, 16, 18, 16)
        state_layout.addWidget(self._section("识别状态"))
        self.target_value = self._value("未选择", accent=True)
        self.gesture_value = self._value("等待手势")
        self.light_value = self._value("无")
        state_layout.addWidget(self._muted("当前目标"))
        state_layout.addWidget(self.target_value)
        state_layout.addWidget(self._muted("稳定手势"))
        state_layout.addWidget(self.gesture_value)
        state_layout.addWidget(self._muted("目标灯光"))
        state_layout.addWidget(self.light_value)
        side.addWidget(state_panel)

        rooms_panel = QFrame(objectName="Panel")
        rooms_layout = QVBoxLayout(rooms_panel)
        rooms_layout.setContentsMargins(14, 14, 14, 14)
        rooms_layout.addWidget(self._section("房间设备"))
        self.room_cards = {}
        for room in ROOMS:
            card = RoomCard(room)
            self.room_cards[room] = card
            rooms_layout.addWidget(card)
        side.addWidget(rooms_panel)

        log_panel = QFrame(objectName="Panel")
        log_layout = QVBoxLayout(log_panel)
        log_layout.setContentsMargins(14, 14, 14, 14)
        log_layout.addWidget(self._section("操作日志"))
        self.log = QListWidget()
        self.log.addItem("系统已就绪，等待手势控制")
        log_layout.addWidget(self.log)
        side.addWidget(log_panel, 1)
        body.addLayout(side, 3)
        page.addLayout(body, 1)

    @staticmethod
    def _section(text):
        label = QLabel(text)
        label.setObjectName("SectionTitle")
        return label

    @staticmethod
    def _muted(text):
        label = QLabel(text)
        label.setObjectName("Muted")
        return label

    @staticmethod
    def _value(text, accent=False):
        label = QLabel(text)
        label.setObjectName("AccentValue" if accent else "Value")
        return label

    def start_camera(self):
        if self.worker and self.worker.isRunning():
            return
        self.worker = VisionWorker(self)
        self.worker.frame_ready.connect(self.update_frame)
        self.worker.state_changed.connect(self.update_state)
        self.worker.command_ready.connect(self.execute_command)
        self.worker.camera_error.connect(self.show_camera_error)
        self.worker.finished.connect(self.camera_stopped)
        self.worker.start()
        self.camera_badge.setText("● 摄像头在线")
        self.camera_badge.setStyleSheet("color:#46D69A; font-weight:600;")
        self.camera_button.setText("停止摄像头")

    def stop_camera(self):
        if self.worker:
            self.worker.stop()
            self.worker = None
        self.camera_stopped()

    def toggle_camera(self):
        if self.worker and self.worker.isRunning():
            self.stop_camera()
        else:
            self.start_camera()

    def camera_stopped(self):
        self.camera_badge.setText("● 摄像头已停止")
        self.camera_badge.setStyleSheet("color:#8391A8; font-weight:600;")
        self.camera_button.setText("启动摄像头")
        self.video.setText("摄像头已停止")

    def update_frame(self, image):
        pixmap = QPixmap.fromImage(image)
        self.video.setPixmap(pixmap.scaled(self.video.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))

    def update_state(self, state):
        room = state["room"]
        self.last_room = room
        self.target_value.setText(room)
        self.gesture_value.setText(state["gesture"] if state["detected"] else "请伸手控制")
        self.light_value.setText(self.home.get_status(room) if room in ROOMS else "无")
        self._refresh_rooms(room)

    def execute_command(self, room, gesture):
        event = self.home.set_light(room, gesture == "开启")
        self.light_value.setText(self.home.get_status(room))
        self._refresh_rooms(room)
        if event:
            self.log.insertItem(0, f"{event.time}  {event.room}灯 · {event.action}")
            while self.log.count() > 50:
                self.log.takeItem(self.log.count() - 1)

    def _refresh_rooms(self, active=None):
        snapshot = self.home.snapshot()
        for room, card in self.room_cards.items():
            card.set_state(snapshot[room], room == active)

    def show_camera_error(self, message):
        QMessageBox.warning(self, "摄像头错误", message)
        self.camera_stopped()

    def closeEvent(self, event: QCloseEvent):
        self.stop_camera()
        event.accept()


def main():
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setStyleSheet(APP_STYLE)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()

