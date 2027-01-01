"""Controlo de teclado para Windows via SendInput (stdlib + ctypes).

API pública:
- is_available()
- type_text(text, interval_ms=0)
- press_key(key)
- hotkey(*keys)
- key_down(key)
- key_up(key)
"""

from __future__ import annotations

import ctypes
import time
from ctypes import wintypes
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# Disponibilidade / Win32
# ---------------------------------------------------------------------------

IS_WINDOWS = hasattr(ctypes, "windll")

if IS_WINDOWS:
    _user32 = ctypes.WinDLL("user32", use_last_error=True)
    _kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
else:
    _user32 = None
    _kernel32 = None

ULONG_PTR = getattr(wintypes, "ULONG_PTR", ctypes.c_size_t)
DWORD = wintypes.DWORD
WORD = wintypes.WORD
UINT = wintypes.UINT
LONG = wintypes.LONG

INPUT_MOUSE = 0
INPUT_KEYBOARD = 1
INPUT_HARDWARE = 2

KEYEVENTF_EXTENDEDKEY = 0x0001
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_UNICODE = 0x0004
KEYEVENTF_SCANCODE = 0x0008

# Teclas estendidas (precisam do flag EXTENDEDKEY)
_EXTENDED_VKS = {
    0x21,  # PRIOR (PageUp)
    0x22,  # NEXT (PageDown)
    0x23,  # END
    0x24,  # HOME
    0x25,  # LEFT
    0x26,  # UP
    0x27,  # RIGHT
    0x28,  # DOWN
    0x2D,  # INSERT
    0x2E,  # DELETE
    0x5B,  # LWIN
    0x5C,  # RWIN
    0x6F,  # DIVIDE (numpad /)
    0x90,  # NUMLOCK
    0x2C,  # SNAPSHOT (PrintScreen)
}


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", LONG),
        ("dy", LONG),
        ("mouseData", DWORD),
        ("dwFlags", DWORD),
        ("time", DWORD),
        ("dwExtraInfo", ULONG_PTR),
    ]


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", WORD),
        ("wScan", WORD),
        ("dwFlags", DWORD),
        ("time", DWORD),
        ("dwExtraInfo", ULONG_PTR),
    ]


class HARDWAREINPUT(ctypes.Structure):
    _fields_ = [
        ("uMsg", DWORD),
        ("wParamL", WORD),
        ("wParamH", WORD),
    ]


class INPUTUNION(ctypes.Union):
    _fields_ = [
        ("mi", MOUSEINPUT),
        ("ki", KEYBDINPUT),
        ("hi", HARDWAREINPUT),
    ]


class INPUT(ctypes.Structure):
    _anonymous_ = ("union",)
    _fields_ = [
        ("type", DWORD),
        ("union", INPUTUNION),
    ]


if IS_WINDOWS:
    _user32.SendInput.argtypes = [UINT, ctypes.POINTER(INPUT), ctypes.c_int]
    _user32.SendInput.restype = UINT
    _user32.MapVirtualKeyW.argtypes = [UINT, UINT]
    _user32.MapVirtualKeyW.restype = UINT
    _user32.VkKeyScanW.argtypes = [wintypes.WCHAR]
    _user32.VkKeyScanW.restype = wintypes.SHORT


# ---------------------------------------------------------------------------
# Mapa de teclas
# ---------------------------------------------------------------------------

def _build_key_map() -> Dict[str, int]:
    km: Dict[str, int] = {
        # Modificadores
        "ctrl": 0x11,        # VK_CONTROL
        "control": 0x11,
        "lctrl": 0xA2,       # VK_LCONTROL
        "leftctrl": 0xA2,
        "leftcontrol": 0xA2,
        "rctrl": 0xA3,       # VK_RCONTROL
        "rightctrl": 0xA3,
        "rightcontrol": 0xA3,
        "alt": 0x12,         # VK_MENU
        "menu": 0x12,
        "lalt": 0xA4,        # VK_LMENU
        "leftalt": 0xA4,
        "ralt": 0xA5,        # VK_RMENU
        "rightalt": 0xA5,
        "altgr": 0xA5,
        "shift": 0x10,       # VK_SHIFT
        "lshift": 0xA0,      # VK_LSHIFT
        "leftshift": 0xA0,
        "rshift": 0xA1,      # VK_RSHIFT
        "rightshift": 0xA1,
        "win": 0x5B,         # VK_LWIN
        "windows": 0x5B,
        "lwin": 0x5B,
        "leftwin": 0x5B,
        "rwin": 0x5C,        # VK_RWIN
        "rightwin": 0x5C,
        "meta": 0x5B,
        "super": 0x5B,
        "cmd": 0x5B,
        "command": 0x5B,

        # Controlo básico
        "enter": 0x0D,       # VK_RETURN
        "return": 0x0D,
        "\n": 0x0D,
        "esc": 0x1B,         # VK_ESCAPE
        "escape": 0x1B,
        "tab": 0x09,         # VK_TAB
        "\t": 0x09,
        "space": 0x20,       # VK_SPACE
        "spacebar": 0x20,
        " ": 0x20,
        "backspace": 0x08,   # VK_BACK
        "back": 0x08,
        "bs": 0x08,
        "delete": 0x2E,      # VK_DELETE
        "del": 0x2E,
        "insert": 0x2D,      # VK_INSERT
        "ins": 0x2D,

        # Navegação
        "home": 0x24,
        "end": 0x23,
        "pageup": 0x21,
        "pgup": 0x21,
        "prior": 0x21,
        "pagedown": 0x22,
        "pgdn": 0x22,
        "next": 0x22,
        "up": 0x26,
        "arrowup": 0x26,
        "down": 0x28,
        "arrowdown": 0x28,
        "left": 0x25,
        "arrowleft": 0x25,
        "right": 0x27,
        "arrowright": 0x27,

        # Locks / sistema
        "capslock": 0x14,
        "caps": 0x14,
        "numlock": 0x90,
        "scrolllock": 0x91,
        "printscreen": 0x2C,
        "prtsc": 0x2C,
        "prtscr": 0x2C,
        "pause": 0x13,
        "break": 0x13,

        # Apps/context menu
        "apps": 0x5D,
        "menuapp": 0x5D,
        "contextmenu": 0x5D,
    }

    # F1-F24
    for i in range(1, 25):
        km[f"f{i}"] = 0x6F + i  # VK_F1 = 0x70

    # Letras A-Z
    for i in range(ord("a"), ord("z") + 1):
        ch = chr(i)
        km[ch] = ord(ch.upper())  # VK_A..VK_Z = 0x41..0x5A

    # Números 0-9 (linha principal)
    for i in range(0, 10):
        km[str(i)] = 0x30 + i  # VK_0..VK_9

    # Numpad
    for i in range(0, 10):
        km[f"num{i}"] = 0x60 + i      # VK_NUMPAD0..9
        km[f"numpad{i}"] = 0x60 + i
        km[f"kp{i}"] = 0x60 + i

    km.update({
        "numlock": 0x90,
        "multiply": 0x6A,
        "nummultiply": 0x6A,
        "kp*": 0x6A,
        "add": 0x6B,
        "numadd": 0x6B,
        "kp+": 0x6B,
        "separator": 0x6C,
        "subtract": 0x6D,
        "numsubtract": 0x6D,
        "kp-": 0x6D,
        "decimal": 0x6E,
        "numdecimal": 0x6E,
        "kp.": 0x6E,
        "divide": 0x6F,
        "numdivide": 0x6F,
        "kp/": 0x6F,
    })

    # Símbolos/pontuação comuns (nomes alternativos)
    km.update({
        "-": 0xBD,       # VK_OEM_MINUS
        "minus": 0xBD,
        "=": 0xBB,       # VK_OEM_PLUS
        "equals": 0xBB,
        "[": 0xDB,       # VK_OEM_4
        "]": 0xDD,       # VK_OEM_6
        "\\": 0xDC,      # VK_OEM_5
        ";": 0xBA,       # VK_OEM_1
        "'": 0xDE,       # VK_OEM_7
        ",": 0xBC,       # VK_OEM_COMMA
        ".": 0xBE,       # VK_OEM_PERIOD
        "/": 0xBF,       # VK_OEM_2
        "`": 0xC0,       # VK_OEM_3
    })

    return km


KEY_MAP = _build_key_map()

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _result(ok: bool, action: str, message: str, data: Any = None,
            error: Optional[str] = None) -> Dict[str, Any]:
    return {
        "ok": bool(ok),
        "action": str(action),
        "message": str(message),
        "data": data,
        "error": error,
    }


def _last_error_message(default: str = "Erro desconhecido do Win32") -> str:
    if not IS_WINDOWS:
        return "SendInput indisponível fora do Windows"
    code = ctypes.get_last_error()
    if not code:
        return default
    try:
        msg = ctypes.FormatError(code).strip()
    except Exception:
        msg = default
    return f"[WinError {code}] {msg}"


def _normalize_key_name(key: Any) -> str:
    if not isinstance(key, str):
        raise TypeError(f"nome de tecla deve ser str, recebido: {type(key).__name__}")
    name = key.strip().lower()
    if not name:
        raise ValueError("nome de tecla vazio")
    # Normaliza separadores comuns
    name = name.replace("_", "").replace(" ", "")
    # Aliases com hífen comuns
    aliases = {
        "page-up": "pageup",
        "page-down": "pagedown",
        "print-screen": "printscreen",
        "caps-lock": "capslock",
        "num-lock": "numlock",
        "scroll-lock": "scrolllock",
    }
    return aliases.get(name, name)


def _resolve_vk(key: Any) -> int:
    name = _normalize_key_name(key)
    if name in KEY_MAP:
        return KEY_MAP[name]

    # Tecla literal de 1 caractere não mapeada explicitamente: tenta VkKeyScanW
    if len(key.strip()) == 1 and IS_WINDOWS:
        ch = key.strip()
        vk_scan = _user32.VkKeyScanW(wintypes.WCHAR(ch))
        if vk_scan != -1:
            vk = vk_scan & 0xFF
            if vk:
                return int(vk)

    raise ValueError(f"tecla não reconhecida: {key!r}")


def _is_extended(vk: int) -> bool:
    return vk in _EXTENDED_VKS


def _send_inputs(inputs: List[INPUT]) -> None:
    if not IS_WINDOWS:
        raise OSError("SendInput só está disponível no Windows")
    if not inputs:
        return
    n = len(inputs)
    arr = (INPUT * n)(*inputs)
    sent = _user32.SendInput(n, arr, ctypes.sizeof(INPUT))
    if sent != n:
        raise OSError(f"SendInput enviou {sent}/{n} eventos: {_last_error_message()}")


def _make_key_input(vk: int, key_up: bool = False, scan: int = 0,
                    flags: int = 0) -> INPUT:
    inp = INPUT()
    inp.type = INPUT_KEYBOARD
    inp.ki = KEYBDINPUT()
    inp.ki.wVk = WORD(vk & 0xFFFF)
    inp.ki.wScan = WORD(scan & 0xFFFF)
    dw_flags = flags
    if key_up:
        dw_flags |= KEYEVENTF_KEYUP
    # Marca extended quando aplicável (setas, home/end, etc.)
    if vk and _is_extended(vk) and not (dw_flags & KEYEVENTF_UNICODE):
        dw_flags |= KEYEVENTF_EXTENDEDKEY
    inp.ki.dwFlags = DWORD(dw_flags)
    inp.ki.time = DWORD(0)
    inp.ki.dwExtraInfo = ULONG_PTR(0)
    return inp


def _make_unicode_input(code_unit: int, key_up: bool = False) -> INPUT:
    inp = INPUT()
    inp.type = INPUT_KEYBOARD
    inp.ki = KEYBDINPUT()
    inp.ki.wVk = WORD(0)
    inp.ki.wScan = WORD(code_unit & 0xFFFF)
    flags = KEYEVENTF_UNICODE
    if key_up:
        flags |= KEYEVENTF_KEYUP
    inp.ki.dwFlags = DWORD(flags)
    inp.ki.time = DWORD(0)
    inp.ki.dwExtraInfo = ULONG_PTR(0)
    return inp


def _key_down_input(vk: int) -> INPUT:
    return _make_key_input(vk, key_up=False)


def _key_up_input(vk: int) -> INPUT:
    return _make_key_input(vk, key_up=True)


def _press_vk(vk: int) -> None:
    _send_inputs([_key_down_input(vk), _key_up_input(vk)])


def _sleep_interval_ms(interval_ms: int) -> None:
    if interval_ms > 0:
        time.sleep(interval_ms / 1000.0)


def _validate_interval(interval_ms: Any) -> int:
    if isinstance(interval_ms, bool) or not isinstance(interval_ms, int):
        raise TypeError(f"interval_ms deve ser int, recebido: {type(interval_ms).__name__}")
    if interval_ms < 0:
        raise ValueError("interval_ms não pode ser negativo")
    if interval_ms > 60000:
        raise ValueError("interval_ms excessivo (máximo 60000)")
    return interval_ms


def _iter_utf16_code_units(text: str) -> List[int]:
    # UTF-16LE code units (inclui surrogate pairs quando necessário)
    data = text.encode("utf-16-le")
    units: List[int] = []
    for i in range(0, len(data), 2):
        units.append(int.from_bytes(data[i:i + 2], "little"))
    return units


# ---------------------------------------------------------------------------
# API pública
# ---------------------------------------------------------------------------

def is_available() -> Dict[str, Any]:
    """Indica se o controlo de teclado está disponível neste ambiente."""
    available = bool(IS_WINDOWS and _user32 is not None)
    msg = "SendInput disponível" if available else "SendInput indisponível (requer Windows)"
    return _result(
        ok=available,
        action="is_available",
        message=msg,
        data={"platform_windows": IS_WINDOWS},
        error=None if available else msg,
    )


def key_down(key: str) -> Dict[str, Any]:
    """Mantém uma tecla pressionada (sem soltar)."""
    try:
        if not IS_WINDOWS:
            return _result(False, "key_down", "SendInput indisponível fora do Windows",
                           data={"key": key}, error="unsupported_platform")
        vk = _resolve_vk(key)
        _send_inputs([_key_down_input(vk)])
        return _result(True, "key_down", f"Tecla pressionada: {key}",
                       data={"key": key, "vk": vk}, error=None)
    except Exception as exc:
        return _result(False, "key_down", f"Falha ao pressionar tecla: {key}",
                       data={"key": key}, error=str(exc))


def key_up(key: str) -> Dict[str, Any]:
    """Solta uma tecla previamente pressionada."""
    try:
        if not IS_WINDOWS:
            return _result(False, "key_up", "SendInput indisponível fora do Windows",
                           data={"key": key}, error="unsupported_platform")
        vk = _resolve_vk(key)
        _send_inputs([_key_up_input(vk)])
        return _result(True, "key_up", f"Tecla solta: {key}",
                       data={"key": key, "vk": vk}, error=None)
    except Exception as exc:
        return _result(False, "key_up", f"Falha ao soltar tecla: {key}",
                       data={"key": key}, error=str(exc))


def press_key(key: str) -> Dict[str, Any]:
    """Pressiona e solta uma tecla."""
    try:
        if not IS_WINDOWS:
            return _result(False, "press_key", "SendInput indisponível fora do Windows",
                           data={"key": key}, error="unsupported_platform")
        vk = _resolve_vk(key)
        _press_vk(vk)
        return _result(True, "press_key", f"Tecla pressionada: {key}",
                       data={"key": key, "vk": vk}, error=None)
    except Exception as exc:
        return _result(False, "press_key", f"Falha ao pressionar tecla: {key}",
                       data={"key": key}, error=str(exc))

def hotkey(*keys: str) -> Dict[str, Any]:
    """Executa um atalho (ex.: ctrl+c, alt+tab, win+d, ctrl+shift+esc)."""
    try:
        if not IS_WINDOWS:
            return _result(False, "hotkey", "SendInput indisponível fora do Windows",
                           data={"keys": list(keys)}, error="unsupported_platform")
        if len(keys) == 0:
            raise ValueError("hotkey requer pelo menos uma tecla")

        normalized: List[str] = []
        vks: List[int] = []
        for k in keys:
            if not isinstance(k, str):
                raise TypeError(f"tecla do hotkey deve ser str, recebido: {type(k).__name__}")
            name = _normalize_key_name(k)
            # Permite combos passados como "ctrl+c" num único argumento
            if "+" in k:
                parts = [p for p in k.replace(" ", "").split("+") if p]
                if len(parts) > 1:
                    for part in parts:
                        vk = _resolve_vk(part)
                        normalized.append(_normalize_key_name(part))
                        vks.append(vk)
                    continue
            vk = _resolve_vk(k)
            normalized.append(name)
            vks.append(vk)

        if not vks:
            raise ValueError("hotkey não contém teclas válidas")

        # Pressiona na ordem, solta na ordem inversa
        down_inputs = [_key_down_input(vk) for vk in vks]
        up_inputs = [_key_up_input(vk) for vk in reversed(vks)]
        _send_inputs(down_inputs + up_inputs)

        return _result(
            True,
            "hotkey",
            f"Hotkey executado: {'+'.join(normalized)}",
            data={"keys": normalized, "vks": vks},
            error=None,
        )
    except Exception as exc:
        return _result(False, "hotkey", f"Falha ao executar hotkey: {'+'.join(str(k) for k in keys)}",
                       data={"keys": list(keys)}, error=str(exc))


def type_text(text: str, interval_ms: int = 0) -> Dict[str, Any]:
    """Digita texto Unicode usando SendInput (KEYEVENTF_UNICODE).

    Suporta caracteres fora do BMP (surrogate pairs UTF-16) e respeita
    um intervalo opcional entre caracteres (em milissegundos).
    """
    try:
        if not IS_WINDOWS:
            return _result(False, "type_text", "SendInput indisponível fora do Windows",
                           data={"length": len(text) if isinstance(text, str) else None},
                           error="unsupported_platform")
        if not isinstance(text, str):
            raise TypeError(f"text deve ser str, recebido: {type(text).__name__}")
        interval = _validate_interval(interval_ms)

        if text == "":
            return _result(True, "type_text", "Nenhum texto para digitar (string vazia)",
                           data={"length": 0, "chars_sent": 0, "interval_ms": interval},
                           error=None)

        chars_sent = 0
        # Envia caractere a caractere para permitir intervalo e reduzir buffers gigantes.
        for ch in text:
            code_units = _iter_utf16_code_units(ch)
            inputs: List[INPUT] = []
            for cu in code_units:
                inputs.append(_make_unicode_input(cu, key_up=False))
                inputs.append(_make_unicode_input(cu, key_up=True))
            _send_inputs(inputs)
            chars_sent += 1
            _sleep_interval_ms(interval)

        return _result(
            True,
            "type_text",
            f"Texto digitado ({chars_sent} caractere(s))",
            data={
                "length": len(text),
                "chars_sent": chars_sent,
                "interval_ms": interval,
            },
            error=None,
        )
    except Exception as exc:
        length = len(text) if isinstance(text, str) else None
        return _result(False, "type_text", "Falha ao digitar texto",
                       data={"length": length, "interval_ms": interval_ms},
                       error=str(exc))


__all__ = [
    "is_available",
    "type_text",
    "press_key",
    "hotkey",
    "key_down",
    "key_up",
    "KEY_MAP",
]
