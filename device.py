from dataclasses import dataclass
from datetime import datetime

from config import ROOMS


@dataclass(frozen=True)
class DeviceEvent:
    time: str
    room: str
    action: str
    status: str


class SmartHome:
    """Virtual device layer; replace methods here when STM32 is connected."""

    def __init__(self):
        self._lights = {room: False for room in ROOMS}

    def set_light(self, room: str, enabled: bool) -> DeviceEvent | None:
        if room not in self._lights:
            return None
        previous = self._lights[room]
        self._lights[room] = enabled
        if previous == enabled:
            return None
        return DeviceEvent(
            time=datetime.now().strftime("%H:%M:%S"),
            room=room,
            action="开启" if enabled else "关闭",
            status=self.get_status(room),
        )

    def get_status(self, room: str) -> str:
        if room not in self._lights:
            return "未连接"
        return "开启" if self._lights[room] else "关闭"

    def snapshot(self) -> dict[str, bool]:
        return dict(self._lights)

