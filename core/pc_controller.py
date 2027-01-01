from __future__ import annotations

"""Fachada do NEURA Dia 3 para orquestrar ações de PC."""

import inspect
import os
import re
import subprocess
from typing import Any

from core import command_router
from core import mouse_control
from core import system_actions

try:
    from core import keyboard_control
except Exception:  # pragma: no cover - módulo opcional no ambiente atual
    keyboard_control = None  # type: ignore[assignment]

try:
    from core import screen_control
except Exception:  # pragma: no cover - módulo opcional no ambiente atual
    screen_control = None  # type: ignore[assignment]


SAFE_APPS = {
    "notepad",
    "calc",
    "calculator",
    "mspaint",
    "paint",
    "explorer",
    "cmd",
    "powershell",
    "pwsh",
    "wt",
    "windows terminal",
    "terminal",
    "code",
    "vscode",
    "chrome",
    "msedge",
    "edge",
    "firefox",
    "wordpad",
    "write",
    "control",
    "taskmgr",
    "snippingtool",
    "magnify",
    "osk",
    "charmap",
}


def _result(ok: bool, action: str, message: str = "", data: Any = None, error: Any = None) -> dict:
    return {
        "ok": bool(ok),
        "action": str(action),
        "message": str(message),
        "data": data,
        "error": error,
    }


class PCController:
    """Controlador central de ações de PC do NEURA."""

    def __init__(self, safe_mode: bool = True, allowed_roots: list[str] | None = None):
        self.safe_mode = bool(safe_mode)
        self.allowed_roots = None if allowed_roots is None else [str(root) for root in allowed_roots]
        self._allowed_roots_norm = None
        if self.allowed_roots is not None:
            self._allowed_roots_norm = [self._normalize_path(root) for root in self.allowed_roots]

        system_safe = getattr(system_actions, "SAFE_APPS", {})
        if isinstance(system_safe, dict):
            system_safe_names = set(system_safe.keys()) | set(system_safe.values())
        else:
            system_safe_names = set(system_safe)

        self._safe_apps_norm = {self._normalize_app_name(app) for app in SAFE_APPS}
        self._safe_apps_norm.update(self._normalize_app_name(app) for app in system_safe_names)

    def is_available(self) -> dict:
        modules = {
            "system_actions": system_actions,
            "mouse_control": mouse_control,
            "keyboard_control": keyboard_control,
            "screen_control": screen_control,
            "command_router": command_router,
        }
        expected = {
            "system_actions": [
                "open_path",
                "open_url",
                "open_app",
                "list_dir",
                "create_folder",
                "get_cwd",
                "file_info",
            ],
            "mouse_control": [
                "click",
                "move_to",
                "move_by",
                "scroll",
                "get_position",
                "double_click",
                "right_click",
            ],
            "keyboard_control": ["type_text", "write", "press", "hotkey", "press_key"],
            "screen_control": [
                "screenshot",
                "capture",
                "screen_size",
                "get_screen_size",
                "list_windows",
                "active_window",
            ],
            "command_router": ["parse_command", "parse", "help_text"],
        }

        availability: dict[str, Any] = {}
        for name, module in modules.items():
            present = module is not None
            functions = {}
            for fn_name in expected.get(name, []):
                functions[fn_name] = bool(present and callable(getattr(module, fn_name, None)))
            availability[name] = {
                "imported": present,
                "functions": functions,
            }

        return _result(
            True,
            "is_available",
            "Disponibilidade dos módulos de controle de PC.",
            availability,
            None,
        )

    def execute_command(self, text: str) -> dict:
        if not isinstance(text, str) or not text.strip():
            return _result(False, "none", "Comando vazio.", None, "missing_command")

        try:
            parsed = self._parse_command(text)
        except Exception as exc:
            return _result(False, "parse", "Falha ao interpretar comando.", None, str(exc))

        if not parsed:
            return {
                "ok": False,
                "action": "none",
                "message": "Não é comando de PC.",
                "data": None,
                "error": None,
            }

        intent = parsed.get("intent")
        args = parsed.get("args")
        if not intent:
            return {
                "ok": False,
                "action": "none",
                "message": "Não é comando de PC.",
                "data": None,
                "error": None,
            }
        if not isinstance(args, dict):
            args = {"value": args}

        return self.dispatch(str(intent), args)

    def dispatch(self, intent: str, args: dict) -> dict:
        if not isinstance(intent, str) or not intent.strip():
            return _result(False, "unknown", "Intenção de comando não informada.", None, "missing_intent")

        if not isinstance(args, dict):
            args = {"value": args}
        else:
            args = dict(args)

        intent_norm = intent.strip().lower()

        try:
            handler = self._handlers().get(intent_norm)
            if handler is None:
                return _result(
                    False,
                    intent_norm,
                    f"Comando de PC não suportado: {intent}.",
                    None,
                    "unsupported_command",
                )

            return handler(intent_norm, args)
        except Exception as exc:
            return _result(False, intent_norm, "Erro ao executar comando de PC.", None, str(exc))

    def open(self, target: str, kind: str | None = None, **kwargs) -> dict:
        """Abre um caminho, URL ou aplicativo."""
        args: dict[str, Any] = {"target": target}
        if kind is not None:
            args["kind"] = kind
        args.update(kwargs)
        return self.dispatch("open", args)

    def click(
        self,
        x: int | None = None,
        y: int | None = None,
        button: str = "left",
        clicks: int = 1,
        **kwargs,
    ) -> dict:
        """Executa um clique de rato."""
        args: dict[str, Any] = {"x": x, "y": y, "button": button, "clicks": clicks}
        args.update(kwargs)
        return self.dispatch("click", args)

    def type(self, text: str, **kwargs) -> dict:
        """Digita texto no teclado."""
        args: dict[str, Any] = {"text": text}
        args.update(kwargs)
        return self.dispatch("type_text", args)

    def hotkey(self, *keys: str, **kwargs) -> dict:
        """Executa um atalho de teclado."""
        key_list: list[str] = []
        for key in keys:
            if isinstance(key, (list, tuple)):
                key_list.extend(str(item) for item in key if str(item).strip())
            else:
                key_str = str(key).strip()
                if key_str:
                    key_list.append(key_str)

        if not key_list:
            raw_keys = kwargs.pop("keys", None)
            if isinstance(raw_keys, str):
                key_list = [part.strip() for part in re.split(r"[+\s,]+", raw_keys) if part.strip()]
            elif isinstance(raw_keys, (list, tuple)):
                key_list = [str(item).strip() for item in raw_keys if str(item).strip()]

        args: dict[str, Any] = {"keys": key_list}
        args.update(kwargs)
        return self.dispatch("hotkey", args)

    def screenshot(self, path: str | None = None, **kwargs) -> dict:
        """Captura a tela."""
        args: dict[str, Any] = {}
        if path is not None:
            args["path"] = path
        args.update(kwargs)
        return self.dispatch("screenshot", args)

    def help(self):
        return command_router.help_text()

    # ------------------------------------------------------------------
    # Dispatch table / handlers
    # ------------------------------------------------------------------

    def _handlers(self):
        return {
            "open": self._handle_open,
            "open_path": self._handle_open_path,
            "open_file": self._handle_open_path,
            "open_folder": self._handle_open_path,
            "open_url": self._handle_open_url,
            "open_app": self._handle_open_app,
            "launch_app": self._handle_open_app,
            "list_dir": self._handle_list_dir,
            "ls": self._handle_list_dir,
            "dir": self._handle_list_dir,
            "create_folder": self._handle_create_folder,
            "mkdir": self._handle_create_folder,
            "get_cwd": self._handle_get_cwd,
            "cwd": self._handle_get_cwd,
            "pwd": self._handle_get_cwd,
            "file_info": self._handle_file_info,
            "info": self._handle_file_info,
            "stat": self._handle_file_info,
            "click": self._handle_click,
            "mouse_click": self._handle_click,
            "left_click": self._handle_click,
            "right_click": self._handle_click,
            "double_click": self._handle_click,
            "move_mouse": self._handle_move_mouse,
            "mouse_move": self._handle_move_mouse,
            "move": self._handle_move_mouse,
            "move_to": self._handle_move_mouse,
            "move_by": self._handle_move_by,
            "scroll": self._handle_scroll,
            "mouse_scroll": self._handle_scroll,
            "mouse_position": self._handle_mouse_position,
            "position": self._handle_mouse_position,
            "get_position": self._handle_mouse_position,
            "type_text": self._handle_type_text,
            "type": self._handle_type_text,
            "write": self._handle_type_text,
            "keyboard_type": self._handle_type_text,
            "press": self._handle_press,
            "press_key": self._handle_press,
            "hotkey": self._handle_hotkey,
            "shortcut": self._handle_hotkey,
            "screenshot": self._handle_screenshot,
            "capture": self._handle_screenshot,
            "screen_size": self._handle_screen_size,
            "list_windows": self._handle_list_windows,
            "active_window": self._handle_active_window,
        }

    def _parse_command(self, text: str) -> dict | None:
        parser = getattr(command_router, "parse_command", None)
        if not callable(parser):
            parser = getattr(command_router, "parse", None)
        if not callable(parser):
            raise AttributeError("command_router não expõe função de parse compatível")

        parsed = parser(text)
        if parsed is None or parsed is False:
            return None

        if isinstance(parsed, dict):
            intent = parsed.get("intent") or parsed.get("action") or parsed.get("command") or parsed.get("name")
            if intent is None:
                return None
            intent_str = str(intent).strip().lower()
            if not intent_str or intent_str in {"none", "unknown", "not_command", "no_command", "noop"}:
                return None

            args = parsed.get("args")
            if args is None:
                args = parsed.get("params")
            if args is None:
                args = parsed.get("arguments")
            if args is None:
                args = parsed.get("parameters")
            if args is None:
                args = {k: v for k, v in parsed.items() if k not in {"intent", "action", "command", "name", "confidence", "raw"}}
            if not isinstance(args, dict):
                args = {"value": args}
            return {"intent": intent_str, "args": args}

        if isinstance(parsed, (tuple, list)) and len(parsed) >= 2:
            intent, args = parsed[0], parsed[1]
            if intent is None:
                return None
            intent_str = str(intent).strip().lower()
            if not intent_str or intent_str in {"none", "unknown", "not_command", "no_command", "noop"}:
                return None
            if not isinstance(args, dict):
                args = {"value": args}
            return {"intent": intent_str, "args": args}

        if isinstance(parsed, str):
            intent_str = parsed.strip().lower()
            if not intent_str or intent_str in {"none", "unknown", "not_command", "no_command", "noop"}:
                return None
            return {"intent": intent_str, "args": {}}

        return None

    # ------------------------------------------------------------------
    # System actions
    # ------------------------------------------------------------------

    def _handle_open(self, _intent: str, args: dict) -> dict:
        target = self._pick(args, "target", "path", "url", "app", "value")
        kind = str(self._pick(args, "kind", "type", default="") or "").strip().lower()
        if target is None or not str(target).strip():
            return _result(False, "open", "Destino não informado.", None, "missing_target")

        target_str = str(target).strip()
        if kind in {"url", "link", "site"} or self._looks_like_url(target_str):
            return self._handle_open_url("open_url", {"url": target_str})
        if kind in {"app", "application", "program", "programa", "exe"}:
            return self._handle_open_app("open_app", {"app": target_str})
        if kind in {"path", "file", "folder", "dir", "pasta", "arquivo"}:
            return self._handle_open_path("open_path", {"path": target_str})

        if self._looks_like_path(target_str):
            return self._handle_open_path("open_path", {"path": target_str})
        return self._handle_open_app("open_app", {"app": target_str})

    def _handle_open_path(self, _intent: str, args: dict) -> dict:
        path = self._pick(args, "path", "target", "file", "folder", "value")
        if path is None or not str(path).strip():
            return _result(False, "open_path", "Caminho não informado.", None, "missing_path")

        path_str = str(path).strip()
        if not self._is_path_allowed(path_str):
            return _result(
                False,
                "open_path",
                "Caminho bloqueado por política de segurança.",
                {"path": path_str, "allowed_roots": self.allowed_roots},
                "path_not_allowed",
            )

        fn = getattr(system_actions, "open_path", None)
        if not callable(fn):
            return _result(False, "open_path", "Ação open_path indisponível.", None, "action_unavailable")
        data = fn(path_str)
        return self._normalize_action_result("open_path", data, "Caminho aberto.")

    def _handle_open_url(self, _intent: str, args: dict) -> dict:
        url = self._pick(args, "url", "target", "value")
        if url is None or not str(url).strip():
            return _result(False, "open_url", "URL não informada.", None, "missing_url")

        url_str = str(url).strip()
        fn = getattr(system_actions, "open_url", None)
        if not callable(fn):
            return _result(False, "open_url", "Ação open_url indisponível.", None, "action_unavailable")
        data = fn(url_str)
        return self._normalize_action_result("open_url", data, "URL aberta.")

    def _handle_open_app(self, _intent: str, args: dict) -> dict:
        app = self._pick(args, "app", "target", "name", "command", "value")
        if app is None or not str(app).strip():
            return _result(False, "open_app", "Aplicativo não informado.", None, "missing_app")

        app_str = str(app).strip()

        if self._looks_like_path(app_str) and not self._is_path_allowed(app_str):
            return _result(
                False,
                "open_app",
                "Caminho bloqueado por política de segurança.",
                {"app": app_str, "allowed_roots": self.allowed_roots},
                "path_not_allowed",
            )

        if self.safe_mode and not self._is_safe_app(app_str):
            return _result(
                False,
                "open_app",
                "Aplicativo bloqueado pelo modo seguro.",
                {"app": app_str, "safe_mode": True},
                "app_not_allowed",
            )

        # Quando safe_mode está desligado, permite apps fora da lista segura do system_actions.
        if not self.safe_mode and not self._is_safe_app(app_str):
            return self._open_app_unrestricted(app_str)

        fn = getattr(system_actions, "open_app", None)
        if not callable(fn):
            return _result(False, "open_app", "Ação open_app indisponível.", None, "action_unavailable")
        data = fn(app_str)
        return self._normalize_action_result("open_app", data, "Aplicativo aberto.")

    def _open_app_unrestricted(self, app_str: str) -> dict:
        try:
            parts = self._split_command(app_str)
            if not parts:
                return _result(False, "open_app", "Comando de aplicativo inválido.", None, "invalid_command")

            executable = parts[0]
            resolved = self._resolve_executable(executable)
            if resolved is None and not self._looks_like_path(executable):
                # Deixa o Windows resolver nomes no PATH via CreateProcess sem shell.
                resolved = executable
            elif resolved is None:
                return _result(
                    False,
                    "open_app",
                    f"Executável não encontrado: {executable}",
                    {"app": app_str},
                    "executable_not_found",
                )

            argv = [resolved, *parts[1:]]
            proc = subprocess.Popen(  # noqa: S603 - comando explícito, sem shell, máquina do dono
                argv,
                shell=False,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            return _result(
                True,
                "open_app",
                "Aplicativo aberto (modo seguro desativado).",
                {"app": app_str, "pid": proc.pid, "argv": argv, "safe_mode": False},
                None,
            )
        except Exception as exc:
            return _result(False, "open_app", "Falha ao abrir aplicativo.", {"app": app_str}, str(exc))

    def _handle_list_dir(self, _intent: str, args: dict) -> dict:
        path = self._pick(args, "path", "dir", "folder", "target", "value")
        path_str = str(path).strip() if path is not None and str(path).strip() else os.getcwd()

        if not self._is_path_allowed(path_str):
            return _result(
                False,
                "list_dir",
                "Caminho bloqueado por política de segurança.",
                {"path": path_str, "allowed_roots": self.allowed_roots},
                "path_not_allowed",
            )

        fn = getattr(system_actions, "list_dir", None)
        if not callable(fn):
            return _result(False, "list_dir", "Ação list_dir indisponível.", None, "action_unavailable")

        limit = args.get("limit", 50)
        data = self._call_compatible(fn, {"path": path_str, "limit": limit})
        return self._normalize_action_result("list_dir", data, "Diretório listado.")

    def _handle_create_folder(self, _intent: str, args: dict) -> dict:
        path = self._pick(args, "path", "dir", "folder", "target", "value")
        if path is None or not str(path).strip():
            return _result(False, "create_folder", "Caminho não informado.", None, "missing_path")

        path_str = str(path).strip()
        if not self._is_path_allowed(path_str):
            return _result(
                False,
                "create_folder",
                "Caminho bloqueado por política de segurança.",
                {"path": path_str, "allowed_roots": self.allowed_roots},
                "path_not_allowed",
            )

        fn = getattr(system_actions, "create_folder", None)
        if not callable(fn):
            return _result(False, "create_folder", "Ação create_folder indisponível.", None, "action_unavailable")
        data = fn(path_str)
        return self._normalize_action_result("create_folder", data, "Pasta criada.")

    def _handle_get_cwd(self, _intent: str, _args: dict) -> dict:
        fn = getattr(system_actions, "get_cwd", None)
        if not callable(fn):
            return _result(False, "get_cwd", "Ação get_cwd indisponível.", None, "action_unavailable")
        data = fn()
        return self._normalize_action_result("get_cwd", data, "Diretório atual obtido.")

    def _handle_file_info(self, _intent: str, args: dict) -> dict:
        path = self._pick(args, "path", "file", "target", "value")
        if path is None or not str(path).strip():
            return _result(False, "file_info", "Caminho não informado.", None, "missing_path")

        path_str = str(path).strip()
        if not self._is_path_allowed(path_str):
            return _result(
                False,
                "file_info",
                "Caminho bloqueado por política de segurança.",
                {"path": path_str, "allowed_roots": self.allowed_roots},
                "path_not_allowed",
            )

        fn = getattr(system_actions, "file_info", None)
        if not callable(fn):
            return _result(False, "file_info", "Ação file_info indisponível.", None, "action_unavailable")
        data = fn(path_str)
        return self._normalize_action_result("file_info", data, "Informações do arquivo obtidas.")

    # ------------------------------------------------------------------
    # Mouse
    # ------------------------------------------------------------------

    def _handle_click(self, intent: str, args: dict) -> dict:
        if mouse_control is None:
            return _result(False, "click", "Módulo de mouse indisponível.", None, "module_unavailable")

        x = self._to_number_or_none(self._pick(args, "x"))
        y = self._to_number_or_none(self._pick(args, "y"))
        button = str(self._pick(args, "button", default="left") or "left").lower().strip()
        clicks = self._to_int(self._pick(args, "clicks", "count", default=1), 1)
        duration_ms = self._to_int(self._pick(args, "duration_ms", "duration", default=0), 0)

        if intent == "double_click" or button in {"double", "double_click"} or clicks == 2:
            fn = self._get_module_function(mouse_control, ["double_click", "click"])
            if fn is None:
                return _result(False, "click", "Ação de duplo clique indisponível.", None, "action_unavailable")
            payload = {"x": x, "y": y, "button": "left", "clicks": 2, "duration_ms": duration_ms}
            data = self._call_compatible(fn, payload)
            return self._normalize_action_result("click", data, "Duplo clique executado.")

        if intent == "right_click" or button in {"right", "secondary", "right_click"}:
            fn = self._get_module_function(mouse_control, ["right_click", "click"])
            if fn is None:
                return _result(False, "click", "Ação de clique direito indisponível.", None, "action_unavailable")
            if getattr(fn, "__name__", "") == "right_click":
                payload = {"x": x, "y": y}
            else:
                payload = {"x": x, "y": y, "button": "right", "clicks": 1, "duration_ms": duration_ms}
            data = self._call_compatible(fn, payload)
            return self._normalize_action_result("click", data, "Clique direito executado.")

        fn = self._get_module_function(mouse_control, ["click", "left_click"])
        if fn is None:
            return _result(False, "click", "Ação de clique indisponível.", None, "action_unavailable")
        payload = {"x": x, "y": y, "button": button or "left", "clicks": clicks, "duration_ms": duration_ms}
        data = self._call_compatible(fn, payload)
        return self._normalize_action_result("click", data, "Clique executado.")

    def _handle_move_mouse(self, _intent: str, args: dict) -> dict:
        if mouse_control is None:
            return _result(False, "move_mouse", "Módulo de mouse indisponível.", None, "module_unavailable")

        x = self._to_number_or_none(self._pick(args, "x"))
        y = self._to_number_or_none(self._pick(args, "y"))
        if x is None or y is None:
            return _result(False, "move_mouse", "Coordenadas x/y não informadas.", None, "missing_coordinates")

        duration_ms = self._to_int(self._pick(args, "duration_ms", "duration", default=0), 0)
        fn = self._get_module_function(mouse_control, ["move_to", "move", "move_mouse"])
        if fn is None:
            return _result(False, "move_mouse", "Ação de mover mouse indisponível.", None, "action_unavailable")

        payload = {"x": int(x), "y": int(y), "duration_ms": duration_ms, "duration": duration_ms}
        data = self._call_compatible(fn, payload)
        return self._normalize_action_result("move_mouse", data, "Mouse movido.")

    def _handle_move_by(self, _intent: str, args: dict) -> dict:
        if mouse_control is None:
            return _result(False, "move_by", "Módulo de mouse indisponível.", None, "module_unavailable")

        dx = self._to_number_or_none(self._pick(args, "dx", "x"))
        dy = self._to_number_or_none(self._pick(args, "dy", "y"))
        if dx is None or dy is None:
            return _result(False, "move_by", "Deslocamento dx/dy não informado.", None, "missing_coordinates")

        duration_ms = self._to_int(self._pick(args, "duration_ms", "duration", default=0), 0)
        fn = self._get_module_function(mouse_control, ["move_by"])
        if fn is None:
            return _result(False, "move_by", "Ação move_by indisponível.", None, "action_unavailable")

        data = self._call_compatible(fn, {"dx": int(dx), "dy": int(dy), "duration_ms": duration_ms})
        return self._normalize_action_result("move_by", data, "Mouse movido por deslocamento.")

    def _handle_scroll(self, _intent: str, args: dict) -> dict:
        if mouse_control is None:
            return _result(False, "scroll", "Módulo de mouse indisponível.", None, "module_unavailable")

        amount = self._to_int(self._pick(args, "amount", "clicks", "delta", "value", default=0), 0)
        x = self._to_number_or_none(self._pick(args, "x"))
        y = self._to_number_or_none(self._pick(args, "y"))

        fn = self._get_module_function(mouse_control, ["scroll", "mouse_scroll"])
        if fn is None:
            return _result(False, "scroll", "Ação de scroll indisponível.", None, "action_unavailable")

        data = self._call_compatible(fn, {"amount": amount, "clicks": amount, "x": x, "y": y})
        return self._normalize_action_result("scroll", data, "Scroll executado.")

    def _handle_mouse_position(self, _intent: str, _args: dict) -> dict:
        if mouse_control is None:
            return _result(False, "mouse_position", "Módulo de mouse indisponível.", None, "module_unavailable")

        fn = self._get_module_function(mouse_control, ["get_position", "position", "get_pos"])
        if fn is None:
            return _result(False, "mouse_position", "Ação de posição do mouse indisponível.", None, "action_unavailable")

        data = self._call_compatible(fn, {})
        return self._normalize_action_result("mouse_position", data, "Posição do mouse obtida.")

    # ------------------------------------------------------------------
    # Keyboard
    # ------------------------------------------------------------------

    def _handle_type_text(self, _intent: str, args: dict) -> dict:
        if keyboard_control is None:
            return _result(False, "type_text", "Módulo de teclado indisponível.", None, "module_unavailable")

        text = self._pick(args, "text", "value", "content", "message")
        if text is None:
            return _result(False, "type_text", "Texto não informado.", None, "missing_text")

        fn = self._get_module_function(keyboard_control, ["type_text", "write", "typewrite", "type"])
        if fn is None:
            return _result(False, "type_text", "Ação de digitação indisponível.", None, "action_unavailable")

        payload = {
            "text": str(text),
            "interval": self._to_number_or_none(self._pick(args, "interval", "delay")),
            "delay": self._to_number_or_none(self._pick(args, "delay", "interval")),
        }
        data = self._call_compatible(fn, payload)
        return self._normalize_action_result("type_text", data, "Texto digitado.")

    def _handle_press(self, _intent: str, args: dict) -> dict:
        if keyboard_control is None:
            return _result(False, "press_key", "Módulo de teclado indisponível.", None, "module_unavailable")

        key = self._pick(args, "key", "keys", "value")
        if key is None:
            return _result(False, "press_key", "Tecla não informada.", None, "missing_key")

        if isinstance(key, (list, tuple)):
            keys = [str(item).strip() for item in key if str(item).strip()]
            if len(keys) == 1:
                key = keys[0]
            elif len(keys) > 1:
                return self._handle_hotkey("hotkey", {"keys": keys})
            else:
                return _result(False, "press_key", "Tecla não informada.", None, "missing_key")

        fn = self._get_module_function(keyboard_control, ["press_key", "press", "tap"])
        if fn is None:
            return _result(False, "press_key", "Ação de pressionar tecla indisponível.", None, "action_unavailable")

        data = self._call_compatible(fn, {"key": str(key)})
        return self._normalize_action_result("press_key", data, "Tecla pressionada.")

    def _handle_hotkey(self, _intent: str, args: dict) -> dict:
        if keyboard_control is None:
            return _result(False, "hotkey", "Módulo de teclado indisponível.", None, "module_unavailable")

        keys = self._pick(args, "keys", "key", "hotkey", "shortcut", "combo", "value")
        key_list = self._normalize_keys(keys)
        if not key_list:
            return _result(False, "hotkey", "Atalho não informado.", None, "missing_keys")

        fn = self._get_module_function(keyboard_control, ["hotkey", "press_hotkey", "shortcut"])
        if fn is None:
            return _result(False, "hotkey", "Ação de atalho indisponível.", None, "action_unavailable")

        data = self._call_hotkey(fn, key_list)
        return self._normalize_action_result("hotkey", data, "Atalho executado.")

    # ------------------------------------------------------------------
    # Screen
    # ------------------------------------------------------------------

    def _handle_screenshot(self, _intent: str, args: dict) -> dict:
        if screen_control is None:
            return _result(False, "screenshot", "Módulo de tela indisponível.", None, "module_unavailable")

        path = self._pick(args, "path", "file", "filename", "target", "value")
        payload: dict[str, Any] = {}
        if path is not None and str(path).strip():
            path_str = str(path).strip()
            if not self._is_path_allowed(path_str):
                return _result(
                    False,
                    "screenshot",
                    "Caminho bloqueado por política de segurança.",
                    {"path": path_str, "allowed_roots": self.allowed_roots},
                    "path_not_allowed",
                )
            payload = {"path": path_str, "file": path_str, "filename": path_str, "filepath": path_str}

        fn = self._get_module_function(screen_control, ["screenshot", "take_screenshot", "capture", "capture_screen"])
        if fn is None:
            return _result(False, "screenshot", "Ação de screenshot indisponível.", None, "action_unavailable")

        data = self._call_compatible(fn, payload)
        return self._normalize_action_result("screenshot", data, "Screenshot capturado.")

    def _handle_screen_size(self, _intent: str, _args: dict) -> dict:
        if screen_control is None:
            return _result(False, "screen_size", "Módulo de tela indisponível.", None, "module_unavailable")

        fn = self._get_module_function(screen_control, ["screen_size", "get_screen_size", "size", "get_size"])
        if fn is None:
            return _result(False, "screen_size", "Ação de tamanho da tela indisponível.", None, "action_unavailable")

        data = self._call_compatible(fn, {})
        return self._normalize_action_result("screen_size", data, "Tamanho da tela obtido.")

    def _handle_list_windows(self, _intent: str, _args: dict) -> dict:
        if screen_control is None:
            return _result(False, "list_windows", "Módulo de tela indisponível.", None, "module_unavailable")

        fn = self._get_module_function(screen_control, ["list_windows", "get_windows", "windows"])
        if fn is None:
            return _result(False, "list_windows", "Ação de listar janelas indisponível.", None, "action_unavailable")

        data = self._call_compatible(fn, {})
        return self._normalize_action_result("list_windows", data, "Janelas listadas.")

    def _handle_active_window(self, _intent: str, _args: dict) -> dict:
        if screen_control is None:
            return _result(False, "active_window", "Módulo de tela indisponível.", None, "module_unavailable")

        fn = self._get_module_function(screen_control, ["active_window", "get_active_window", "foreground_window"])
        if fn is None:
            return _result(False, "active_window", "Ação de janela ativa indisponível.", None, "action_unavailable")

        data = self._call_compatible(fn, {})
        return self._normalize_action_result("active_window", data, "Janela ativa obtida.")

    # ------------------------------------------------------------------
    # Utilities
    # ------------------------------------------------------------------

    def _normalize_action_result(self, action: str, data: Any, default_message: str = "OK") -> dict:
        if isinstance(data, dict):
            if {"ok", "action", "message", "data", "error"}.issubset(data.keys()):
                normalized = dict(data)
                normalized["ok"] = bool(normalized.get("ok"))
                normalized["action"] = str(normalized.get("action") or action)
                normalized["message"] = str(normalized.get("message") or default_message)
                return normalized

            if "ok" in data or "success" in data:
                ok = bool(data.get("ok", data.get("success")))
                message = str(data.get("message") or (default_message if ok else "Falha."))
                error = data.get("error")
                payload = data.get("data", data)
                return _result(ok, action, message, payload, error)

            return _result(True, action, default_message, data, None)

        if data is None:
            return _result(True, action, default_message, None, None)

        if isinstance(data, bool):
            if data:
                return _result(True, action, default_message, {"result": data}, None)
            return _result(False, action, "Falha.", {"result": data}, "operation_failed")

        if isinstance(data, (str, int, float, list, tuple)):
            return _result(True, action, default_message, data, None)

        return _result(True, action, default_message, data, None)

    def _get_module_function(self, module: Any, candidates: list[str]):
        if module is None:
            return None
        for name in candidates:
            fn = getattr(module, name, None)
            if callable(fn):
                return fn
        return None

    def _call_hotkey(self, func, keys: list[str]):
        try:
            return func(*keys)
        except TypeError:
            pass
        try:
            return func(keys)
        except TypeError:
            pass
        return self._call_compatible(
            func,
            {"keys": keys, "hotkey": keys, "shortcut": keys, "combo": "+".join(keys), "key": "+".join(keys)},
        )

    def _call_compatible(self, func, args_dict: dict):
        clean = {key: value for key, value in args_dict.items() if value is not None}

        try:
            signature = inspect.signature(func)
        except (TypeError, ValueError):
            signature = None

        if signature is None:
            if clean:
                try:
                    return func(**clean)
                except TypeError:
                    try:
                        return func(*clean.values())
                    except TypeError:
                        return func()
            return func()

        params = list(signature.parameters.values())
        param_names = {p.name for p in params}
        accepts_kwargs = any(p.kind == inspect.Parameter.VAR_KEYWORD for p in params)

        call_kwargs = {k: v for k, v in clean.items() if k in param_names or accepts_kwargs}
        if call_kwargs:
            try:
                return func(**call_kwargs)
            except TypeError:
                pass

        positional = [
            p
            for p in params
            if p.kind in (inspect.Parameter.POSITIONAL_ONLY, inspect.Parameter.POSITIONAL_OR_KEYWORD)
        ]

        positional_values = [clean[p.name] for p in positional if p.name in clean]
        if positional_values:
            try:
                return func(*positional_values)
            except TypeError:
                pass

        if clean:
            try:
                return func(*clean.values())
            except TypeError:
                pass

        return func()

    def _normalize_keys(self, keys: Any) -> list[str]:
        if keys is None:
            return []
        if isinstance(keys, str):
            parts = [part.strip() for part in re.split(r"[+\s,]+", keys) if part.strip()]
            return parts or ([keys.strip()] if keys.strip() else [])
        if isinstance(keys, (list, tuple)):
            out: list[str] = []
            for item in keys:
                if isinstance(item, str):
                    chunks = [part.strip() for part in re.split(r"[+\s,]+", item) if part.strip()]
                    if chunks:
                        out.extend(chunks)
                    elif item.strip():
                        out.append(item.strip())
                else:
                    text = str(item).strip()
                    if text:
                        out.append(text)
            return out
        text = str(keys).strip()
        return [text] if text else []

    def _is_path_allowed(self, path: str) -> bool:
        if self._allowed_roots_norm is None:
            return True
        if not isinstance(path, str) or not path.strip():
            return False

        try:
            target = self._normalize_path(path)
        except Exception:
            return False

        for root in self._allowed_roots_norm:
            try:
                if os.path.commonpath([root, target]) == root:
                    return True
            except Exception:
                continue
        return False

    def _is_safe_app(self, app: str) -> bool:
        candidates = self._app_name_candidates(app)
        return any(candidate in self._safe_apps_norm for candidate in candidates)

    def _app_name_candidates(self, app: str) -> set[str]:
        raw = str(app).strip().strip('"').strip("'")
        if not raw:
            return set()

        # tenta extrair primeiro token do comando
        token = raw
        try:
            parts = self._split_command(raw)
            if parts:
                token = parts[0]
        except Exception:
            token = raw.split()[0] if raw.split() else raw

        normalized = self._normalize_app_name(token)
        base = self._normalize_app_name(os.path.basename(normalized))
        stem = self._normalize_app_name(os.path.splitext(os.path.basename(normalized))[0])

        no_exe = normalized[:-4] if normalized.endswith(".exe") else normalized
        base_no_exe = base[:-4] if base.endswith(".exe") else base

        candidates = {normalized, base, stem, no_exe, base_no_exe}
        candidates.discard("")
        return candidates

    def _normalize_path(self, path: str) -> str:
        expanded = os.path.expandvars(os.path.expanduser(str(path).strip().strip('"').strip("'")))
        absolute = os.path.abspath(expanded)
        real = os.path.realpath(absolute)
        return os.path.normcase(os.path.normpath(real))

    def _normalize_app_name(self, app: str) -> str:
        value = str(app).strip().lower().strip('"').strip("'")
        if not value:
            return ""
        value = value.replace("/", "\\")
        return value

    def _looks_like_url(self, value: str) -> bool:
        lowered = str(value).strip().lower()
        return lowered.startswith(("http://", "https://", "www.", "mailto:"))

    def _looks_like_path(self, value: str) -> bool:
        raw = str(value).strip().strip('"').strip("'")
        if not raw:
            return False
        if raw.startswith(("~", ".", "\\\\", "/")):
            return True
        if re.match(r"^[A-Za-z]:[\\/]", raw):
            return True
        if os.path.exists(os.path.expandvars(os.path.expanduser(raw))):
            return True
        if "\\" in raw or "/" in raw:
            return True
        return False

    def _split_command(self, command: str) -> list[str]:
        try:
            return [part for part in __import__("shlex").split(command, posix=False) if part]
        except Exception:
            return [part for part in str(command).strip().split() if part]

    def _resolve_executable(self, name: str) -> str | None:
        raw = str(name).strip().strip('"').strip("'")
        if not raw:
            return None

        expanded = os.path.expandvars(os.path.expanduser(raw))
        if os.path.isabs(expanded) or "\\" in expanded or "/" in expanded:
            if os.path.exists(expanded):
                return expanded
            # tenta com .exe
            if os.path.exists(expanded + ".exe"):
                return expanded + ".exe"
            return None

        path = os.environ.get("PATH", "")
        exts = [ext.lower() for ext in os.environ.get("PATHEXT", ".EXE;.BAT;.CMD;.COM").split(";") if ext]
        for directory in path.split(os.pathsep):
            directory = directory.strip().strip('"')
            if not directory:
                continue
            base = os.path.join(directory, expanded)
            candidates = [base]
            _, ext = os.path.splitext(base)
            if not ext:
                candidates.extend(base + ext_candidate for ext_candidate in exts)
            for candidate in candidates:
                if os.path.isfile(candidate):
                    return candidate
        return None

    def _pick(self, args: dict, *keys: str, default: Any = None) -> Any:
        if not isinstance(args, dict):
            return default
        for key in keys:
            if key in args and args[key] is not None:
                return args[key]
        return default

    def _to_int(self, value: Any, default: int = 0) -> int:
        try:
            if isinstance(value, bool):
                return default
            return int(value)
        except Exception:
            return default

    def _to_number_or_none(self, value: Any) -> int | float | None:
        if value is None or isinstance(value, bool):
            return None
        if isinstance(value, int):
            return value
        if isinstance(value, float):
            return int(value) if value.is_integer() else value
        if isinstance(value, str):
            stripped = value.strip()
            if not stripped:
                return None
            try:
                if re.fullmatch(r"[+-]?\d+", stripped):
                    return int(stripped)
                number = float(stripped)
                return int(number) if number.is_integer() else number
            except Exception:
                return None
        return None
