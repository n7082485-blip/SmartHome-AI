import cv2
import mediapipe as mp
from PySide6.QtCore import QThread, Signal
from PySide6.QtGui import QImage

from config import CAMERA_HEIGHT, CAMERA_INDEX, CAMERA_WIDTH, RELEASE_FRAMES, STABLE_FRAMES
from gesture import recognize_gesture


class VisionWorker(QThread):
    frame_ready = Signal(QImage)
    state_changed = Signal(dict)
    command_ready = Signal(str, str)
    camera_error = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._running = False
        self._candidate = "未知"
        self._candidate_frames = 0
        self._active_command = None
        self._release_frames = 0

    def stop(self):
        self._running = False
        self.wait(2500)

    @staticmethod
    def _room_for_x(x, width):
        return ("客厅", "卧室", "厨房")[min(2, max(0, int(x * 3 / width)))]

    @staticmethod
    def _palm_center(hand, width, height):
        ids = (0, 5, 9, 13, 17)
        x = sum(hand.landmark[i].x for i in ids) / len(ids)
        y = sum(hand.landmark[i].y for i in ids) / len(ids)
        return int(x * width), int(y * height)

    def _stabilize(self, raw):
        if raw == self._candidate:
            self._candidate_frames += 1
        else:
            self._candidate, self._candidate_frames = raw, 1
        if raw in {"开启", "关闭", "确认"} and self._candidate_frames >= STABLE_FRAMES:
            return raw
        return "识别中"

    def run(self):
        capture = cv2.VideoCapture(CAMERA_INDEX, cv2.CAP_DSHOW)
        if not capture.isOpened():
            capture = cv2.VideoCapture(CAMERA_INDEX)
        if not capture.isOpened():
            self.camera_error.emit("无法打开摄像头，请检查系统权限或摄像头占用情况。")
            return

        capture.set(cv2.CAP_PROP_FRAME_WIDTH, CAMERA_WIDTH)
        capture.set(cv2.CAP_PROP_FRAME_HEIGHT, CAMERA_HEIGHT)
        hands_api = mp.solutions.hands
        drawer = mp.solutions.drawing_utils
        landmark_style = drawer.DrawingSpec(color=(43, 205, 255), thickness=2, circle_radius=4)
        connection_style = drawer.DrawingSpec(color=(255, 255, 255), thickness=2, circle_radius=2)
        self._running = True

        with hands_api.Hands(
            static_image_mode=False,
            max_num_hands=1,
            model_complexity=1,
            min_detection_confidence=0.65,
            min_tracking_confidence=0.65,
        ) as hands:
            while self._running:
                ok, frame = capture.read()
                if not ok:
                    self.camera_error.emit("摄像头画面读取失败。")
                    break
                frame = cv2.flip(frame, 1)
                height, width = frame.shape[:2]
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                rgb.flags.writeable = False
                result = hands.process(rgb)
                room, raw, gesture, detected = "未选择", "未知", "无", False

                if result.multi_hand_landmarks:
                    detected = True
                    hand = result.multi_hand_landmarks[0]
                    center = self._palm_center(hand, width, height)
                    room = self._room_for_x(center[0], width)
                    raw = recognize_gesture(hand)
                    gesture = self._stabilize(raw)
                    drawer.draw_landmarks(frame, hand, hands_api.HAND_CONNECTIONS, landmark_style, connection_style)
                    cv2.circle(frame, center, 12, (43, 205, 255), -1)
                    cv2.circle(frame, center, 18, (255, 255, 255), 2)

                    if gesture in {"开启", "关闭"}:
                        if gesture != self._active_command:
                            self.command_ready.emit(room, gesture)
                            self._active_command = gesture
                        self._release_frames = 0
                    else:
                        self._release_frames += 1
                        if self._release_frames >= RELEASE_FRAMES:
                            self._active_command = None
                            self._release_frames = 0
                else:
                    self._candidate, self._candidate_frames = "未知", 0
                    self._active_command, self._release_frames = None, 0

                for boundary in (width // 3, width * 2 // 3):
                    cv2.line(frame, (boundary, 0), (boundary, height), (190, 205, 220), 1)
                for index, label in enumerate(("LIVING", "BEDROOM", "KITCHEN")):
                    x1, x2 = index * width // 3, (index + 1) * width // 3
                    color = (43, 205, 255) if room != "未选择" and x1 <= center[0] < x2 else (155, 165, 175) if detected else (115, 125, 135)
                    cv2.putText(frame, label, (x1 + 18, 34), cv2.FONT_HERSHEY_SIMPLEX, 0.62, color, 2, cv2.LINE_AA)

                self.state_changed.emit({"detected": detected, "room": room, "gesture": gesture, "raw": raw})
                display = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                image = QImage(display.data, width, height, display.strides[0], QImage.Format_RGB888).copy()
                self.frame_ready.emit(image)

        capture.release()

