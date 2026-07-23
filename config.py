from pathlib import Path
import sys


APP_NAME = "SmartHome AI"
APP_VERSION = "1.0.0"
ROOMS = ("客厅", "卧室", "厨房")


def resource_path(relative_path: str) -> Path:
    """Return a path that works in source mode and PyInstaller bundles."""
    base_path = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base_path / relative_path


FONT_PATH = resource_path("assets/font/MSYH.TTC")
CAMERA_INDEX = 0
CAMERA_WIDTH = 960
CAMERA_HEIGHT = 540
STABLE_FRAMES = 4
RELEASE_FRAMES = 6

