import os
import sys
from pathlib import Path


def resource_path(relative_path):
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    return os.path.join(base_path, relative_path)


def app_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[2]


def mac_bundle() -> Path | None:
    if sys.platform == "darwin" and getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent.parent
    return None


def data_dir() -> Path:
    override = os.environ.get("APMYX_DATA_DIR")
    if override:
        path = Path(override).expanduser().resolve()
    elif mac_bundle():
        path = Path.home() / "Library/Application Support/apmyx"
    else:
        path = app_dir()
    path.mkdir(parents=True, exist_ok=True)
    return path


def tools_dir() -> Path:
    bundle = mac_bundle()
    return bundle / "Helpers/tools/bin" if bundle else app_dir() / "tools"
