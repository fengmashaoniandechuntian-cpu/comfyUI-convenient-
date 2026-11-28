"""Local settings for ComfyUI-Wan-Toolkit.

Everything user-specific lives under the portable package's ``user_data`` folder
(never inside the ComfyUI folder, so updating ComfyUI keeps it), e.g.::

    user_data/
      wan3/config.json      {"workspace": "...", "region": "cn-beijing"}
      wan3/api_key.dpapi    the Bailian API key, encrypted with Windows DPAPI

The DPAPI file uses the same hex format as PowerShell's ConvertFrom-SecureString,
so keys saved by the earlier PowerShell launcher can be reused. A DPAPI blob can
only be decrypted by the same Windows account on the same computer.
"""

import ctypes
import json
import os
import sys
from ctypes import wintypes
from pathlib import Path

REGIONS = (
    "cn-beijing", "ap-southeast-1", "ap-northeast-1",
    "eu-central-1", "us-east-1", "cn-hongkong",
)


def data_dir() -> Path:
    """Folder for user data: set by the launcher, else <package root>/user_data."""
    env = os.environ.get("COMFYUI_WAN_DATA", "").strip()
    if env:
        return Path(env)
    # <root>/ComfyUI/custom_nodes/ComfyUI-Wan-Toolkit/settings_store.py
    return Path(__file__).resolve().parents[3] / "user_data"


def wan3_dir() -> Path:
    return data_dir() / "wan3"


# ---------------------------------------------------------------- DPAPI

class _Blob(ctypes.Structure):
    _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]


def _blob(data: bytes) -> _Blob:
    buf = ctypes.create_string_buffer(data, len(data))
    return _Blob(len(data), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char)))


def _take(blob: _Blob) -> bytes:
    try:
        return ctypes.string_at(blob.pbData, blob.cbData)
    finally:
        ctypes.windll.kernel32.LocalFree(blob.pbData)


def protect(text: str) -> str:
    """Encrypt for the current Windows user; returns PowerShell-compatible hex."""
    if sys.platform != "win32":
        raise RuntimeError("DPAPI is only available on Windows.")
    out = _Blob()
    raw = text.encode("utf-16-le")
    if not ctypes.windll.crypt32.CryptProtectData(
            ctypes.byref(_blob(raw)), None, None, None, None, 0, ctypes.byref(out)):
        raise ctypes.WinError()
    return _take(out).hex()


def unprotect(hex_text: str) -> str:
    if sys.platform != "win32":
        raise RuntimeError("DPAPI is only available on Windows.")
    out = _Blob()
    data = bytes.fromhex(hex_text.strip())
    if not ctypes.windll.crypt32.CryptUnprotectData(
            ctypes.byref(_blob(data)), None, None, None, None, 0, ctypes.byref(out)):
        raise ctypes.WinError()
    return _take(out).decode("utf-16-le")


# ---------------------------------------------------------------- Wan 3.0 settings

def load_wan3() -> dict:
    """Return {"workspace", "region", "key"}; environment variables take priority."""
    folder = wan3_dir()
    saved = {}
    cfg = folder / "config.json"
    if cfg.is_file():
        try:
            saved = json.loads(cfg.read_text(encoding="utf-8-sig"))
        except ValueError:
            saved = {}
    key = os.environ.get("DASHSCOPE_API_KEY", "").strip()
    key_file = folder / "api_key.dpapi"
    if not key and key_file.is_file():
        try:
            key = unprotect(key_file.read_text(encoding="ascii")).strip()
        except (OSError, ValueError):
            raise RuntimeError(
                "无法解密已保存的百炼 API Key（只能由保存它的同一 Windows 账户读取），请重新填写。\n"
                "The saved Bailian API key cannot be decrypted by this Windows account. Please enter it again."
            ) from None
    return {
        "workspace": os.environ.get("DASHSCOPE_WORKSPACE_ID", "").strip() or str(saved.get("workspace", "")).strip(),
        "region": os.environ.get("DASHSCOPE_REGION", "").strip() or str(saved.get("region", "")).strip() or "cn-beijing",
        "key": key,
    }


def save_wan3(workspace: str = None, region: str = None, key: str = None) -> None:
    """Persist settings; only the arguments that are not None are changed."""
    folder = wan3_dir()
    folder.mkdir(parents=True, exist_ok=True)
    cfg = folder / "config.json"
    current = {}
    if cfg.is_file():
        try:
            current = json.loads(cfg.read_text(encoding="utf-8-sig"))
        except ValueError:
            current = {}
    if workspace is not None:
        current["workspace"] = workspace.strip()
    if region is not None:
        current["region"] = region.strip()
    tmp = cfg.with_suffix(".tmp")
    tmp.write_text(json.dumps(current, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, cfg)
    if key is not None:
        target = folder / "api_key.dpapi"
        tmp = target.with_suffix(".tmp")
        tmp.write_text(protect(key.strip()), encoding="ascii")
        os.replace(tmp, target)
