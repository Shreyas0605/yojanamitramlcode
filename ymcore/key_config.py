"""Load local AI provider keys from an ignored, editable file.

The file is checked for changes whenever an AI operation or web request starts.
Deployment environment variables remain the fallback when the file is absent or a
key is left blank.
"""
from __future__ import annotations

import os
import threading
from pathlib import Path

from dotenv import dotenv_values

_ROOT = Path(__file__).resolve().parent.parent
_KEY_NAMES = ("NVIDIA_API_KEY", "NVIDIA_INTEGRATED_API_KEY", "GEMINI_API_KEY", "FREELLMAPI_API_KEY")
_lock = threading.RLock()
_base_env: dict[str, str | None] | None = None
_signature: tuple | None = None
_loaded: dict[str, str] = {}


def key_file_path() -> Path:
    """Return the configured key file, defaulting to ``<project>/api_keys.env``."""
    configured = os.getenv("YM_API_KEYS_FILE")
    path = Path(configured).expanduser() if configured else _ROOT / "api_keys.env"
    return path.resolve()


def refresh_api_keys() -> set[str]:
    """Apply changed non-empty local keys to the process environment.

    Returns the provider key names whose effective values changed. Empty values
    mean “use the environment/.env value”, so editing one provider won't clear
    the other provider's configured key.
    """
    global _base_env, _signature, _loaded
    with _lock:
        if _base_env is None:
            _base_env = {name: os.environ.get(name) for name in _KEY_NAMES}

        path = key_file_path()
        try:
            stat = path.stat()
            signature = (str(path), stat.st_mtime_ns, stat.st_size)
        except FileNotFoundError:
            signature = (str(path), None, None)
        if signature == _signature:
            return set()

        values = dotenv_values(path) if signature[1] is not None else {}
        changed: set[str] = set()
        for name in _KEY_NAMES:
            # Parallel extraction workers receive a distinct key in NVIDIA_API_KEY.
            # Do not replace it with the shared local key-file value.
            worker_key_override = os.getenv("YM_NVIDIA_WORKER_KEY_OVERRIDE") == "1"
            value = None if worker_key_override and name.startswith("NVIDIA_") else values.get(name)
            value = value.strip() if isinstance(value, str) else ""
            effective = value or _base_env.get(name)
            current = os.environ.get(name)
            if effective:
                os.environ[name] = effective
            else:
                os.environ.pop(name, None)
            if current != effective:
                changed.add(name)
        _loaded = {name: os.environ[name] for name in _KEY_NAMES if os.environ.get(name)}
        _signature = signature
        return changed


def key_status() -> dict[str, bool]:
    """Return only whether each supported key is configured; never return secrets."""
    refresh_api_keys()
    # NVIDIA_INTEGRATED_API_KEY and FREELLMAPI_API_KEY are accepted aliases for
    # routing, but the public status contract reports the two provider families.
    return {name: bool(os.getenv(name)) for name in ("NVIDIA_API_KEY", "GEMINI_API_KEY")}
