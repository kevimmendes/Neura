"""M?dulo de controlo do PC (Windows) - fachada Dia 3.

Wrapper fino sobre o PCController para manter o pacote `system/` alinhado
com o plano do Dia 3. A implementa??o principal vive em `core/`.
"""

from __future__ import annotations

from typing import Any

from core.pc_controller import PCController


class Computer(PCController):
    """Controlador de PC com nome de dom?nio do pacote system/."""


_default_controller: Computer | None = None


def get_controller() -> Computer:
    global _default_controller
    if _default_controller is None:
        _default_controller = Computer()
    return _default_controller


def execute(command: str) -> dict[str, Any]:
    """Executa um comando de PC em linguagem natural (PT-BR)."""
    return get_controller().execute_command(command)


def open_path(path: str) -> dict[str, Any]:
    return get_controller().dispatch("open_path", {"path": path})


def open_url(url: str) -> dict[str, Any]:
    return get_controller().dispatch("open_url", {"url": url})


def open_app(app: str) -> dict[str, Any]:
    return get_controller().dispatch("open_app", {"app": app})


def list_dir(path: str = ".", limit: int = 50) -> dict[str, Any]:
    return get_controller().dispatch("list_dir", {"path": path, "limit": limit})


def mouse_move(x: int, y: int) -> dict[str, Any]:
    return get_controller().dispatch("mouse_move", {"x": x, "y": y})


def mouse_click(button: str = "left", x: int | None = None, y: int | None = None) -> dict[str, Any]:
    args: dict[str, Any] = {"button": button}
    if x is not None:
        args["x"] = x
    if y is not None:
        args["y"] = y
    return get_controller().dispatch("click", args)


def type_text(text: str) -> dict[str, Any]:
    return get_controller().dispatch("type_text", {"text": text})


def press_key(key: str) -> dict[str, Any]:
    return get_controller().dispatch("press_key", {"key": key})


def hotkey(*keys: str) -> dict[str, Any]:
    return get_controller().dispatch("hotkey", {"keys": list(keys)})


def screenshot(path: str | None = None) -> dict[str, Any]:
    args: dict[str, Any] = {}
    if path:
        args["path"] = path
    return get_controller().dispatch("screenshot", args)


def screen_size() -> dict[str, Any]:
    return get_controller().dispatch("screen_size", {})


__all__ = [
    "Computer",
    "PCController",
    "get_controller",
    "execute",
    "open_path",
    "open_url",
    "open_app",
    "list_dir",
    "mouse_move",
    "mouse_click",
    "type_text",
    "press_key",
    "hotkey",
    "screenshot",
    "screen_size",
]
