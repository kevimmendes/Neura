"""Controlo de ecrã/captura para o NEURA (Windows, stdlib + ctypes; PIL opcional)."""

from __future__ import annotations

import ctypes
import os
import struct
from datetime import datetime
from pathlib import Path
from typing import Any

try:
    from ctypes import wintypes as _wintypes
except Exception:  # pragma: no cover
    _wintypes = None  # type: ignore[assignment]

try:
    from PIL import ImageGrab  # type: ignore
except Exception:  # pragma: no cover
    ImageGrab = None  # type: ignore[assignment]


_WNDENUMPROC = None
if hasattr(ctypes, "WINFUNCTYPE") and _wintypes is not None:
    _WNDENUMPROC = ctypes.WINFUNCTYPE(_wintypes.BOOL, _wintypes.HWND, _wintypes.LPARAM)


def _result(
    ok: bool,
    action: str,
    message: str,
    data: Any = None,
    error: str | None = None,
) -> dict[str, Any]:
    return {
        "ok": ok,
        "action": action,
        "message": message,
        "data": data,
        "error": error,
    }


_IS_WINDOWS = os.name == "nt" and hasattr(ctypes, "windll")
_user32 = ctypes.windll.user32 if _IS_WINDOWS else None  # type: ignore[attr-defined]
_gdi32 = ctypes.windll.gdi32 if _IS_WINDOWS else None  # type: ignore[attr-defined]


def _is_windows() -> bool:
    return bool(_IS_WINDOWS)


def _get_user32() -> Any:
    if not _is_windows() or _user32 is None:
        raise RuntimeError("API Windows indisponível (ctypes.windll ausente).")
    user32 = _user32
    # Restypes críticos para evitar truncamento de handles em 64-bit.
    user32.GetDC.restype = ctypes.c_void_p
    user32.GetForegroundWindow.restype = ctypes.c_void_p
    user32.GetWindowTextLengthW.restype = ctypes.c_int
    user32.GetWindowTextW.restype = ctypes.c_int
    user32.IsWindowVisible.restype = ctypes.c_int
    user32.EnumWindows.restype = ctypes.c_int
    user32.ReleaseDC.restype = ctypes.c_int
    return user32


def _get_gdi32() -> Any:
    if not _is_windows() or _gdi32 is None:
        raise RuntimeError("API Windows indisponível (ctypes.windll ausente).")
    gdi32 = _gdi32
    gdi32.CreateCompatibleDC.restype = ctypes.c_void_p
    gdi32.CreateCompatibleBitmap.restype = ctypes.c_void_p
    gdi32.SelectObject.restype = ctypes.c_void_p
    gdi32.BitBlt.restype = ctypes.c_int
    gdi32.DeleteObject.restype = ctypes.c_int
    gdi32.DeleteDC.restype = ctypes.c_int
    gdi32.GetDIBits.restype = ctypes.c_int
    return gdi32


def _get_screen_size_ints() -> tuple[int, int]:
    user32 = _get_user32()
    width = int(user32.GetSystemMetrics(0))
    height = int(user32.GetSystemMetrics(1))
    if width <= 0 or height <= 0:
        raise RuntimeError("GetSystemMetrics devolveu dimensões inválidas.")
    return width, height


def _screenshots_dir() -> Path:
    project_dir = Path(__file__).resolve().parent.parent
    data_dir = project_dir / "data" / "screenshots"
    data_dir.mkdir(parents=True, exist_ok=True)
    return data_dir


def _default_screenshot_path(ext: str) -> Path:
    folder = _screenshots_dir()
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
    return folder / f"screenshot_{stamp}{ext}"


def _ensure_bmp_path(target: Path, path_was_none: bool) -> Path:
    if target.suffix.lower() == ".bmp":
        return target
    if path_was_none:
        return target.with_suffix(".bmp")
    # Caminho explícito não-BMP sem PIL: guarda como BMP com extensão .bmp acrescentada.
    if target.suffix:
        return target.with_suffix(target.suffix + ".bmp")
    return target.with_suffix(".bmp")


class _BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [
        ("biSize", ctypes.c_uint32),
        ("biWidth", ctypes.c_int32),
        ("biHeight", ctypes.c_int32),
        ("biPlanes", ctypes.c_uint16),
        ("biBitCount", ctypes.c_uint16),
        ("biCompression", ctypes.c_uint32),
        ("biSizeImage", ctypes.c_uint32),
        ("biXPelsPerMeter", ctypes.c_int32),
        ("biYPelsPerMeter", ctypes.c_int32),
        ("biClrUsed", ctypes.c_uint32),
        ("biClrImportant", ctypes.c_uint32),
    ]


class _BITMAPINFO(ctypes.Structure):
    _fields_ = [("bmiHeader", _BITMAPINFOHEADER)]


def _capture_screen_gdi(path: str, width: int, height: int) -> None:
    user32 = _get_user32()
    gdi32 = _get_gdi32()

    hdc_screen = user32.GetDC(0)
    if not hdc_screen:
        raise RuntimeError("GetDC falhou.")

    hdc_mem = None
    hbitmap = None
    old_obj = None
    try:
        hdc_mem = gdi32.CreateCompatibleDC(hdc_screen)
        if not hdc_mem:
            raise RuntimeError("CreateCompatibleDC falhou.")

        hbitmap = gdi32.CreateCompatibleBitmap(hdc_screen, width, height)
        if not hbitmap:
            raise RuntimeError("CreateCompatibleBitmap falhou.")

        old_obj = gdi32.SelectObject(hdc_mem, hbitmap)
        if not old_obj:
            raise RuntimeError("SelectObject falhou.")

        srccopy = 0x00CC0020
        if not gdi32.BitBlt(hdc_mem, 0, 0, width, height, hdc_screen, 0, 0, srccopy):
            raise RuntimeError("BitBlt falhou.")

        bmi = _BITMAPINFO()
        bmi.bmiHeader.biSize = ctypes.sizeof(_BITMAPINFOHEADER)
        bmi.bmiHeader.biWidth = width
        bmi.bmiHeader.biHeight = -height  # top-down
        bmi.bmiHeader.biPlanes = 1
        bmi.bmiHeader.biBitCount = 32
        bmi.bmiHeader.biCompression = 0  # BI_RGB
        bmi.bmiHeader.biSizeImage = 0

        row_bytes = width * 4
        buffer_size = row_bytes * height
        pixel_buffer = (ctypes.c_ubyte * buffer_size)()

        dib = gdi32.GetDIBits(
            hdc_mem,
            hbitmap,
            0,
            height,
            ctypes.byref(pixel_buffer),
            ctypes.byref(bmi),
            0,  # DIB_RGB_COLORS
        )
        if not dib:
            raise RuntimeError("GetDIBits falhou.")
    finally:
        if hdc_mem and old_obj:
            gdi32.SelectObject(hdc_mem, old_obj)
        if hbitmap:
            gdi32.DeleteObject(hbitmap)
        if hdc_mem:
            gdi32.DeleteDC(hdc_mem)
        if hdc_screen:
            user32.ReleaseDC(0, hdc_screen)

    file_header_size = 14
    info_header_size = 40
    offset = file_header_size + info_header_size
    image_size = row_bytes * height
    file_size = offset + image_size
    file_header = struct.pack("<2sIHHI", b"BM", file_size, 0, 0, offset)
    info_header = struct.pack(
        "<IIIHHIIIIII",
        info_header_size,
        width,
        height,  # bottom-up no ficheiro
        1,
        32,
        0,
        image_size,
        0,
        0,
        0,
        0,
    )

    out_path = Path(path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("wb") as f:
        f.write(file_header)
        f.write(info_header)
        mv = memoryview(pixel_buffer)
        for y in range(height - 1, -1, -1):
            start = y * row_bytes
            f.write(mv[start : start + row_bytes])


def screen_size() -> dict[str, Any]:
    """Obtém o tamanho do ecrã principal (GetSystemMetrics)."""
    action = "screen_size"
    try:
        width, height = _get_screen_size_ints()
        return _result(
            True,
            action,
            "Tamanho do ecrã obtido.",
            {"width": width, "height": height},
        )
    except Exception as e:
        return _result(False, action, "Falha ao obter tamanho do ecrã.", None, str(e))


def screenshot(path: str | None = None) -> dict[str, Any]:
    """Captura o ecrã. Usa PIL se disponível; caso contrário fallback GDI (BMP)."""
    action = "screenshot"
    try:
        if path is None:
            target = _default_screenshot_path(".png" if ImageGrab is not None else ".bmp")
            path_was_none = True
        else:
            target = Path(path)
            path_was_none = False

        target.parent.mkdir(parents=True, exist_ok=True)

        if ImageGrab is not None:
            image = ImageGrab.grab()
            image.save(str(target))
            return _result(
                True,
                action,
                "Screenshot capturada (PIL).",
                {"path": str(target), "backend": "pil"},
            )

        # Fallback GDI (BMP). Sem PIL não há codificação PNG/JPEG fiável em stdlib.
        target = _ensure_bmp_path(target, path_was_none=path_was_none)
        target.parent.mkdir(parents=True, exist_ok=True)
        width, height = _get_screen_size_ints()
        _capture_screen_gdi(str(target), width, height)
        return _result(
            True,
            action,
            "Screenshot capturada (GDI/BMP fallback).",
            {
                "path": str(target),
                "backend": "gdi_bmp",
                "width": width,
                "height": height,
                "pil_available": False,
            },
        )
    except Exception as e:
        msg = str(e)
        if ImageGrab is None and "PIL" in msg.upper():
            msg = f"PIL indisponível e fallback GDI falhou: {msg}"
        return _result(False, action, "Falha ao capturar screenshot.", None, msg)


def list_windows(limit: int = 30) -> dict[str, Any]:
    """Lista janelas visíveis com título (EnumWindows)."""
    action = "list_windows"
    try:
        user32 = _get_user32()
        try:
            limit_int = int(limit)
        except Exception:
            limit_int = 30
        if limit_int < 0:
            limit_int = 0

        if _WNDENUMPROC is None or _wintypes is None:
            raise RuntimeError("Suporte Win32 EnumWindows indisponível neste ambiente.")

        windows: list[dict[str, Any]] = []

        @_WNDENUMPROC
        def _enum_proc(hwnd: int, _lparam: int) -> bool:
            if len(windows) >= limit_int:
                return False
            try:
                if not user32.IsWindowVisible(hwnd):
                    return True
                length = int(user32.GetWindowTextLengthW(hwnd))
                if length <= 0:
                    return True
                buffer = ctypes.create_unicode_buffer(length + 1)
                user32.GetWindowTextW(hwnd, buffer, length + 1)
                title = buffer.value.strip()
                if not title:
                    return True
                windows.append({"hwnd": int(hwnd), "title": title})
            except Exception:
                # Ignora janela problemática e continua enumeração.
                return True
            return True

        user32.EnumWindows(_enum_proc, 0)
        return _result(
            True,
            action,
            f"{len(windows)} janela(s) listada(s).",
            {"windows": windows, "count": len(windows), "limit": limit_int},
        )
    except Exception as e:
        return _result(False, action, "Falha ao listar janelas.", None, str(e))


def get_active_window() -> dict[str, Any]:
    """Obtém a janela ativa (GetForegroundWindow + título)."""
    action = "get_active_window"
    try:
        user32 = _get_user32()
        hwnd = int(user32.GetForegroundWindow() or 0)
        if not hwnd:
            return _result(
                True,
                action,
                "Sem janela ativa.",
                {"hwnd": 0, "title": ""},
            )

        length = int(user32.GetWindowTextLengthW(hwnd))
        title = ""
        if length > 0:
            buffer = ctypes.create_unicode_buffer(length + 1)
            user32.GetWindowTextW(hwnd, buffer, length + 1)
            title = buffer.value.strip()

        return _result(
            True,
            action,
            "Janela ativa obtida.",
            {"hwnd": hwnd, "title": title},
        )
    except Exception as e:
        return _result(False, action, "Falha ao obter janela ativa.", None, str(e))
