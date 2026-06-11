from __future__ import annotations

from typing import Any


class MemoryReader:
    """Optional memory reader plugin. Disabled by default for safety."""

    def __init__(self, enabled: bool = False, offsets: dict[str, str] | None = None) -> None:
        self._enabled = enabled
        self._offsets = offsets or {}
        self._pm = None

    def attach(self, pid: int) -> bool:
        if not self._enabled:
            return False
        try:
            import pymem

            self._pm = pymem.Pymem()
            self._pm.open_process_from_id(pid)
            return True
        except Exception:
            self._pm = None
            return False

    def read(self) -> dict[str, Any]:
        if not self._enabled or self._pm is None:
            return {}

        data: dict[str, Any] = {}
        for key, offset_hex in self._offsets.items():
            try:
                addr = int(offset_hex, 16)
                value = self._pm.read_int(addr)
                data[key] = value
            except Exception:
                continue
        return data

    def detach(self) -> None:
        if self._pm is not None:
            try:
                self._pm.close_process()
            except Exception:
                pass
        self._pm = None
