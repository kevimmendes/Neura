from __future__ import annotations

import ctypes
import math
import platform
import time
from typing import Any, Optional

_IS_WINDOWS = platform.system().lower() == "windows"

try:
    _user32 = ctypes.windll.user32 if _IS_WINDOWS else None  # type: ignore[attr-defined]
except Exception:
    _user32 = None

# Win32 constants
_MOUSEEVENTF_MOVE = 0x0001
_MOUSEEVENTF_LEFTDOWN = 0x0002
_MOUSEEVENTF_LEFTUP = 0x0004
_MOUSEEVENTF_RIGHTDOWN = 0x0008
_MOUSEEVENTF_RIGHTUP = 0x0010
_MOUSEEVENTF_MIDDLEDOWN = 0x0020
_MOUSEEVENTF_MIDDLEUP = 0x0040
_MOUSEEVENTF_WHEEL = 0x0800
_MOUSEEVENTF_HWHEEL = 0x1000
_WHEEL_DELTA = 120
_INPUT_MOUSE = 0

if _IS_WINDOWS:
    ULONG_PTR = ctypes.c_ulonglong if ctypes.sizeof(ctypes.c_void_p) == 8 else ctypes.c_ulong

    class MOUSEINPUT(ctypes.Structure):
        _fields_ = (
            ("dx", ctypes.c_long),
            ("dy", ctypes.c_long),
            ("mouseData", ctypes.c_ulong),
            ("dwFlags", ctypes.c_ulong),
            ("time", ctypes.c_ulong),
            ("dwExtraInfo", ULONG_PTR),
        )

    class _INPUTUNION(ctypes.Union):
        _fields_ = (("mi", MOUSEINPUT),)

    class INPUT(ctypes.Structure):
        _fields_ = (("type", ctypes.c_ulong), ("union", _INPUTUNION))

    class POINT(ctypes.Structure):
        _fields_ = (("x", ctypes.c_long), ("y", ctypes.c_long))
else:
    ULONG_PTR = ctypes.c_ulong

    class MOUSEINPUT(ctypes.Structure):
        _fields_ = ()

    class _INPUTUNION(ctypes.Union):
        _fields_ = ()

    class INPUT(ctypes.Structure):
        _fields_ = ()

    class POINT(ctypes.Structure):
        _fields_ = (("x", ctypes.c_long), ("y", ctypes.c_long))


_BUTTON_FLAGS = {
    "left": (_MOUSEEVENTF_LEFTDOWN, _MOUSEEVENTF_LEFTUP),
    "right": (_MOUSEEVENTF_RIGHTDOWN, _MOUSEEVENTF_RIGHTUP),
    "middle": (_MOUSEEVENTF_MIDDLEDOWN, _MOUSEEVENTF_MIDDLEUP),
}


def _result(ok: bool, action: str, message: str, data: Any = None, error: Optional[str] = None) -> dict:
    return {"ok": bool(ok), "action": str(action), "message": str(message), "data": data, "error": error}


def is_available() -> bool:
    if not _IS_WINDOWS or _user32 is None:
        return False
    try:
        # Basic smoke check: GetCursorPos exists and callable
        return bool(hasattr(_user32, "GetCursorPos") and hasattr(_user32, "SetCursorPos") and hasattr(_user32, "SendInput"))
    except Exception:
        return False


def _require_windows(action: str) -> Optional[dict]:
    if not _IS_WINDOWS:
        return _result(False, action, "Controlo do mouse indisponivel fora do Windows.", None, "not_windows")
    if _user32 is None:
        return _result(False, action, "user32 indisponivel.", None, "user32_unavailable")
    return None


def _coerce_int(value: Any, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, (int,)):
        raise TypeError(f"{name} deve ser int")
    return int(value)


def _normalize_button(button: Any) -> str:
    if not isinstance(button, str):
        raise TypeError("button deve ser str")
    b = button.strip().lower()
    if b not in _BUTTON_FLAGS:
        raise ValueError("button invalido (use: left, right, middle)")
    return b


def _normalize_clicks(clicks: Any) -> int:
    c = _coerce_int(clicks, "clicks")
    if c < 1 or c > 20:
        raise ValueError("clicks deve estar entre 1 e 20")
    return c


def _normalize_duration_ms(duration_ms: Any) -> int:
    d = _coerce_int(duration_ms, "duration_ms")
    if d < 0 or d > 60000:
        raise ValueError("duration_ms deve estar entre 0 e 60000")
    return d


def _normalize_scroll_amount(amount: Any) -> int:
    a = _coerce_int(amount, "amount")
    if a < -10000 or a > 10000:
        raise ValueError("amount fora do intervalo permitido")
    return a


def _current_position() -> tuple[int, int]:
    pt = POINT()
    ok = _user32.GetCursorPos(ctypes.byref(pt))
    if not ok:
        err = ctypes.get_last_error()
        raise OSError(f"GetCursorPos falhou (winerr={err})")
    return int(pt.x), int(pt.y)


def _set_position(x: int, y: int) -> None:
    ok = _user32.SetCursorPos(int(x), int(y))
    if not ok:
        err = ctypes.get_last_error()
        raise OSError(f"SetCursorPos falhou (winerr={err})")


def _send_mouse_input(flags: int, mouse_data: int = 0, dx: int = 0, dy: int = 0) -> None:
    extra = ULONG_PTR(0)
    mi = MOUSEINPUT(int(dx), int(dy), int(mouse_data) & 0xFFFFFFFF, int(flags), 0, extra)
    inp = INPUT(_INPUT_MOUSE, _INPUTUNION(mi))
    sent = _user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))
    if sent != 1:
        err = ctypes.get_last_error()
        raise OSError(f"SendInput falhou (sent={sent}, winerr={err})")


def _smooth_move(x1: int, y1: int, x2: int, y2: int, duration_ms: int) -> None:
    if duration_ms <= 0:
        _set_position(x2, y2)
        return
    steps = max(1, int(math.ceil(duration_ms / 10)))
    start = time.perf_counter()
    for i in range(1, steps + 1):
        t = i / steps
        nx = int(round(x1 + (x2 - x1) * t))
        ny = int(round(y1 + (y2 - y1) * t))
        _set_position(nx, ny)
        if i < steps:
            target = start + (duration_ms / 1000.0) * t
            remaining = target - time.perf_counter()
            if remaining > 0:
                time.sleep(min(remaining, 0.05))
    _set_position(x2, y2)


def _move_cursor(x: int, y: int, duration_ms: int = 0) -> tuple[int, int]:
    x = _coerce_int(x, "x")
    y = _coerce_int(y, "y")
    duration_ms = _normalize_duration_ms(duration_ms)
    cx, cy = _current_position()
    _smooth_move(cx, cy, x, y, duration_ms)
    fx, fy = _current_position()
    return fx, fy


def _maybe_move_to(x: Optional[int], y: Optional[int], action: str) -> Optional[tuple[int, int]]:
    if x is None and y is None:
        return None
    if x is None or y is None:
        raise ValueError("x e y devem ser fornecidos juntos")
    return _move_cursor(x, y, 0)


def get_position() -> dict:
    action = "get_position"
    err = _require_windows(action)
    if err:
        return err
    try:
        x, y = _current_position()
        return _result(True, action, "Posicao atual obtida.", {"x": x, "y": y}, None)
    except Exception as e:
        return _result(False, action, "Falha ao obter posicao do cursor.", None, f"{type(e).__name__}: {e}")


def move_to(x: int, y: int, duration_ms: int = 0) -> dict:
    action = "move_to"
    err = _require_windows(action)
    if err:
        return err
    try:
        fx, fy = _move_cursor(x, y, duration_ms)
        return _result(True, action, "Cursor movido.", {"x": fx, "y": fy, "duration_ms": _normalize_duration_ms(duration_ms)}, None)
    except Exception as e:
        return _result(False, action, "Falha ao mover cursor.", {"x": x, "y": y, "duration_ms": duration_ms}, f"{type(e).__name__}: {e}")


def move_by(dx: int, dy: int, duration_ms: int = 0) -> dict:
    action = "move_by"
    err = _require_windows(action)
    if err:
        return err
    try:
        dx = _coerce_int(dx, "dx")
        dy = _coerce_int(dy, "dy")
        cx, cy = _current_position()
        tx, ty = cx + dx, cy + dy
        fx, fy = _move_cursor(tx, ty, duration_ms)
        return _result(
            True,
            action,
            "Cursor movido por deslocamento.",
            {"from": {"x": cx, "y": cy}, "to": {"x": fx, "y": fy}, "dx": dx, "dy": dy, "duration_ms": _normalize_duration_ms(duration_ms)},
            None,
        )
    except Exception as e:
        return _result(False, action, "Falha ao mover cursor por deslocamento.", {"dx": dx, "dy": dy, "duration_ms": duration_ms}, f"{type(e).__name__}: {e}")


def click(x: Optional[int] = None, y: Optional[int] = None, button: str = "left", clicks: int = 1) -> dict:
    action = "click"
    err = _require_windows(action)
    if err:
        return err
    try:
        btn = _normalize_button(button)
        count = _normalize_clicks(clicks)
        moved_to = _maybe_move_to(x, y, action)
        down_flag, up_flag = _BUTTON_FLAGS[btn]
        for _ in range(count):
            _send_mouse_input(down_flag)
            _send_mouse_input(up_flag)
        px, py = _current_position()
        return _result(
            True,
            action,
            "Clique executado.",
            {"x": px, "y": py, "button": btn, "clicks": count, "moved_to": {"x": moved_to[0], "y": moved_to[1]} if moved_to else None},
            None,
        )
    except Exception as e:
        return _result(False, action, "Falha ao executar clique.", {"x": x, "y": y, "button": button, "clicks": clicks}, f"{type(e).__name__}: {e}")


def double_click(x: Optional[int] = None, y: Optional[int] = None) -> dict:
    action = "double_click"
    res = click(x=x, y=y, button="left", clicks=2)
    res["action"] = action
    if res.get("ok"):
        res["message"] = "Duplo clique executado."
    else:
        res["message"] = "Falha ao executar duplo clique."
    return res


def right_click(x: Optional[int] = None, y: Optional[int] = None) -> dict:
    action = "right_click"
    res = click(x=x, y=y, button="right", clicks=1)
    res["action"] = action
    if res.get("ok"):
        res["message"] = "Clique direito executado."
    else:
        res["message"] = "Falha ao executar clique direito."
    return res


def scroll(amount: int, x: Optional[int] = None, y: Optional[int] = None) -> dict:
    action = "scroll"
    err = _require_windows(action)
    if err:
        return err
    try:
        ticks = _normalize_scroll_amount(amount)
        moved_to = _maybe_move_to(x, y, action)
        # Send in WHEEL_DELTA-sized chunks to avoid overflow/driver quirks.
        remaining = int(ticks)
        direction = 1 if remaining >= 0 else -1
        while remaining != 0:
            step = direction * min(abs(remaining), 120)  # up to 120 ticks per SendInput call
            _send_mouse_input(_MOUSEEVENTF_WHEEL, mouse_data=step * _WHEEL_DELTA)
            remaining -= step
        px, py = _current_position()
        return _result(
            True,
            action,
            "Scroll executado.",
            {"x": px, "y": py, "amount": ticks, "moved_to": {"x": moved_to[0], "y": moved_to[1]} if moved_to else None},
            None,
        )
    except Exception as e:
        return _result(False, action, "Falha ao executar scroll.", {"amount": amount, "x": x, "y": y}, f"{type(e).__name__}: {e}")


def drag_to(x: int, y: int, button: str = "left", duration_ms: int = 200) -> dict:
    action = "drag_to"
    err = _require_windows(action)
    if err:
        return err
    try:
        btn = _normalize_button(button)
        duration_ms = _normalize_duration_ms(duration_ms)
        tx = _coerce_int(x, "x")
        ty = _coerce_int(y, "y")
        sx, sy = _current_position()
        down_flag, up_flag = _BUTTON_FLAGS[btn]
        _send_mouse_input(down_flag)
        try:
            _smooth_move(sx, sy, tx, ty, duration_ms)
        finally:
            # Always attempt to release button to avoid stuck drag.
            try:
                _send_mouse_input(up_flag)
            except Exception:
                pass
        ex, ey = _current_position()
        return _result(
            True,
            action,
            "Arrasto executado.",
            {"from": {"x": sx, "y": sy}, "to": {"x": ex, "y": ey}, "button": btn, "duration_ms": duration_ms},
            None,
        )
    except Exception as e:
        return _result(False, action, "Falha ao executar arrasto.", {"x": x, "y": y, "button": button, "duration_ms": duration_ms}, f"{type(e).__name__}: {e}")


__all__ = [
    "is_available",
    "get_position",
    "move_to",
    "move_by",
    "click",
    "double_click",
    "right_click",
    "scroll",
    "drag_to",
]
