"""Ações de sistema do NEURA (Windows, stdlib-only).

Funções seguras e práticas para abrir caminhos/URLs/apps e manipular
diretórios/ficheiros, com retorno padronizado.
"""

from __future__ import annotations

import os
import shlex
import shutil
import subprocess
import webbrowser
from typing import Any
from urllib.parse import urlparse

__all__ = [
    "SAFE_APPS",
    "open_path",
    "open_url",
    "open_app",
    "list_dir",
    "create_folder",
    "get_cwd",
    "change_cwd",
    "file_info",
]

# Mapa de apps permitidos (nome amigável -> executável/comando base).
SAFE_APPS: dict[str, str] = {
    "notepad": "notepad.exe",
    "calc": "calc.exe",
    "mspaint": "mspaint.exe",
    "explorer": "explorer.exe",
    "cmd": "cmd.exe",
    "powershell": "powershell.exe",
    "code": "code",
}

# Aliases amigáveis -> chave canónica em SAFE_APPS.
_APP_ALIASES: dict[str, str] = {
    "notepad.exe": "notepad",
    "bloco de notas": "notepad",
    "calc.exe": "calc",
    "calculadora": "calc",
    "calculator": "calc",
    "mspaint.exe": "mspaint",
    "paint": "mspaint",
    "explorer.exe": "explorer",
    "explorador": "explorer",
    "cmd.exe": "cmd",
    "prompt": "cmd",
    "command prompt": "cmd",
    "powershell.exe": "powershell",
    "ps": "powershell",
    "code.exe": "code",
    "code.cmd": "code",
    "vscode": "code",
    "vs code": "code",
    "visual studio code": "code",
}

# Máximo de argumentos extra por app (defesa em profundidade).
_APP_MAX_ARGS: dict[str, int] = {
    "notepad": 1,     # opcional: ficheiro
    "calc": 0,
    "mspaint": 1,     # opcional: imagem
    "explorer": 1,    # opcional: pasta/ficheiro
    "cmd": 0,
    "powershell": 0,
    "code": 2,        # opcional: caminhos
}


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


def _normalize_path(path: str) -> str:
    expanded = os.path.expandvars(os.path.expanduser(path.strip()))
    return os.path.normpath(os.path.abspath(expanded))


def _is_non_empty_string(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _resolve_app_key(token: str) -> str | None:
    base = token.strip().lower().strip('"').strip("'")
    if not base:
        return None
    if base in SAFE_APPS:
        return base
    if base in _APP_ALIASES:
        return _APP_ALIASES[base]

    name = os.path.basename(base).lower()
    if name in SAFE_APPS:
        return name
    if name in _APP_ALIASES:
        return _APP_ALIASES[name]

    stem = os.path.splitext(name)[0]
    if stem in SAFE_APPS:
        return stem
    if stem in _APP_ALIASES:
        return _APP_ALIASES[stem]
    return None


def _resolve_executable(name: str) -> str | None:
    found = shutil.which(name)
    if found:
        return found
    return None


def _build_argv(executable: str, extra_args: list[str]) -> list[str]:
    ext = os.path.splitext(executable)[1].lower()
    if ext in {".cmd", ".bat"}:
        comspec = os.environ.get("COMSPEC", "cmd.exe")
        return [comspec, "/c", executable, *extra_args]
    return [executable, *extra_args]


def _entry_info(entry: os.DirEntry[str]) -> dict[str, Any]:
    entry_type = "other"
    try:
        if entry.is_symlink():
            entry_type = "symlink"
        elif entry.is_dir(follow_symlinks=False):
            entry_type = "dir"
        elif entry.is_file(follow_symlinks=False):
            entry_type = "file"
    except OSError:
        entry_type = "unknown"

    size: int | None = None
    try:
        if entry_type == "file":
            size = entry.stat(follow_symlinks=False).st_size
    except OSError:
        size = None

    return {
        "name": entry.name,
        "type": entry_type,
        "size": size,
    }


def open_path(path: str) -> dict[str, Any]:
    """Abre um ficheiro ou pasta no Windows (os.startfile)."""
    action = "open_path"
    try:
        if not _is_non_empty_string(path):
            return _result(False, action, "Caminho vazio ou inválido.", None, "invalid_path")

        target = _normalize_path(path)
        if not os.path.exists(target):
            return _result(
                False,
                action,
                f"Caminho não encontrado: {target}",
                {"path": target},
                "not_found",
            )

        starter = getattr(os, "startfile", None)
        if starter is None:
            return _result(
                False,
                action,
                "os.startfile indisponível nesta plataforma.",
                {"path": target},
                "unsupported_platform",
            )

        starter(target)
        return _result(True, action, f"Caminho aberto: {target}", {"path": target}, None)
    except OSError as exc:
        return _result(False, action, f"Falha ao abrir caminho: {exc}", {"path": path}, str(exc))
    except Exception as exc:  # noqa: BLE001 - fronteira da API do módulo
        return _result(False, action, f"Erro inesperado ao abrir caminho: {exc}", {"path": path}, str(exc))


def open_url(url: str) -> dict[str, Any]:
    """Abre uma URL http/https no browser padrão."""
    action = "open_url"
    try:
        if not _is_non_empty_string(url):
            return _result(False, action, "URL vazia ou inválida.", None, "invalid_url")

        clean = url.strip()
        parsed = urlparse(clean)
        scheme = (parsed.scheme or "").lower()
        if scheme not in {"http", "https"}:
            return _result(
                False,
                action,
                "Apenas URLs http/https são permitidas.",
                {"url": clean, "scheme": scheme},
                "invalid_scheme",
            )
        if not parsed.netloc:
            return _result(
                False,
                action,
                "URL sem host válido.",
                {"url": clean},
                "missing_host",
            )

        opened = webbrowser.open(clean)
        if not opened:
            return _result(
                False,
                action,
                "O browser não aceitou a abertura da URL.",
                {"url": clean},
                "browser_rejected",
            )
        return _result(True, action, f"URL aberta: {clean}", {"url": clean}, None)
    except webbrowser.Error as exc:
        return _result(False, action, f"Falha ao abrir URL: {exc}", {"url": url}, str(exc))
    except Exception as exc:  # noqa: BLE001 - fronteira da API do módulo
        return _result(False, action, f"Erro inesperado ao abrir URL: {exc}", {"url": url}, str(exc))


def open_app(command: str) -> dict[str, Any]:
    """Abre um app permitido (lista segura), sem shell=True."""
    action = "open_app"
    try:
        if not _is_non_empty_string(command):
            return _result(False, action, "Comando vazio ou inválido.", None, "invalid_command")

        raw = command.strip()
        try:
            parts = shlex.split(raw, posix=False)
        except ValueError as exc:
            return _result(False, action, f"Comando malformado: {exc}", {"command": raw}, "parse_error")

        if not parts:
            return _result(False, action, "Comando vazio ou inválido.", {"command": raw}, "invalid_command")

        app_token = parts[0]
        extra_args = parts[1:]
        app_key = _resolve_app_key(app_token)
        if app_key is None:
            return _result(
                False,
                action,
                f"App não permitido: {app_token}",
                {"command": raw, "allowed": sorted(SAFE_APPS.keys())},
                "app_not_allowed",
            )

        max_args = _APP_MAX_ARGS.get(app_key, 0)
        if len(extra_args) > max_args:
            return _result(
                False,
                action,
                f"Args em excesso para '{app_key}' (máx: {max_args}).",
                {
                    "command": raw,
                    "app": app_key,
                    "max_args": max_args,
                    "args_count": len(extra_args),
                },
                "too_many_args",
            )

        executable = SAFE_APPS[app_key]
        resolved = _resolve_executable(executable)
        if resolved is None:
            # Fallback: tenta resolver pelo token canónico (útil em PATHs diferentes).
            resolved = _resolve_executable(app_key)
        if resolved is None:
            return _result(
                False,
                action,
                f"Executável não encontrado para '{app_key}'.",
                {"command": raw, "app": app_key, "executable": executable},
                "executable_not_found",
            )

        argv = _build_argv(resolved, extra_args)
        proc = subprocess.Popen(
            argv,
            shell=False,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return _result(
            True,
            action,
            f"App iniciado: {app_key}",
            {"app": app_key, "pid": proc.pid, "argv": argv},
            None,
        )
    except (OSError, ValueError) as exc:
        return _result(False, action, f"Falha ao iniciar app: {exc}", {"command": command}, str(exc))
    except Exception as exc:  # noqa: BLE001 - fronteira da API do módulo
        return _result(False, action, f"Erro inesperado ao iniciar app: {exc}", {"command": command}, str(exc))


def list_dir(path: str = ".", limit: int = 50) -> dict[str, Any]:
    """Lista entradas de um diretório (nome, tipo, tamanho)."""
    action = "list_dir"
    try:
        if not _is_non_empty_string(path):
            return _result(False, action, "Caminho vazio ou inválido.", None, "invalid_path")
        if not isinstance(limit, int) or isinstance(limit, bool) or limit < 1:
            return _result(
                False,
                action,
                "Limit deve ser um inteiro >= 1.",
                {"limit": limit},
                "invalid_limit",
            )
        limit = min(limit, 500)

        target = _normalize_path(path)
        if not os.path.exists(target):
            return _result(False, action, f"Caminho não encontrado: {target}", {"path": target}, "not_found")
        if not os.path.isdir(target):
            return _result(False, action, f"O caminho não é um diretório: {target}", {"path": target}, "not_directory")

        entries: list[dict[str, Any]] = []
        try:
            with os.scandir(target) as it:
                for entry in it:
                    entries.append(_entry_info(entry))
        except PermissionError as exc:
            return _result(False, action, f"Sem permissão para listar: {target}", {"path": target}, str(exc))

        entries.sort(key=lambda item: (0 if item["type"] == "dir" else 1, str(item["name"]).lower()))
        total = len(entries)
        truncated = total > limit
        if truncated:
            entries = entries[:limit]

        return _result(
            True,
            action,
            f"{len(entries)} item(ns) listado(s) em {target}",
            {
                "path": target,
                "entries": entries,
                "count": len(entries),
                "total": total,
                "truncated": truncated,
                "limit": limit,
            },
            None,
        )
    except OSError as exc:
        return _result(False, action, f"Falha ao listar diretório: {exc}", {"path": path}, str(exc))
    except Exception as exc:  # noqa: BLE001 - fronteira da API do módulo
        return _result(False, action, f"Erro inesperado ao listar diretório: {exc}", {"path": path}, str(exc))


def create_folder(path: str) -> dict[str, Any]:
    """Cria uma pasta (idempotente quando já existe como diretório)."""
    action = "create_folder"
    try:
        if not _is_non_empty_string(path):
            return _result(False, action, "Caminho vazio ou inválido.", None, "invalid_path")

        target = _normalize_path(path)
        if os.path.exists(target):
            if os.path.isdir(target):
                return _result(
                    True,
                    action,
                    f"Pasta já existe: {target}",
                    {"path": target, "created": False},
                    None,
                )
            return _result(
                False,
                action,
                f"Já existe um ficheiro nesse caminho: {target}",
                {"path": target},
                "path_exists_as_file",
            )

        os.makedirs(target, exist_ok=False)
        return _result(True, action, f"Pasta criada: {target}", {"path": target, "created": True}, None)
    except PermissionError as exc:
        return _result(False, action, f"Sem permissão para criar pasta: {exc}", {"path": path}, str(exc))
    except OSError as exc:
        return _result(False, action, f"Falha ao criar pasta: {exc}", {"path": path}, str(exc))
    except Exception as exc:  # noqa: BLE001 - fronteira da API do módulo
        return _result(False, action, f"Erro inesperado ao criar pasta: {exc}", {"path": path}, str(exc))


def get_cwd() -> dict[str, Any]:
    """Retorna o diretório de trabalho atual."""
    action = "get_cwd"
    try:
        cwd = os.getcwd()
        return _result(True, action, f"Diretório atual: {cwd}", {"path": cwd}, None)
    except OSError as exc:
        return _result(False, action, f"Falha ao obter diretório atual: {exc}", None, str(exc))
    except Exception as exc:  # noqa: BLE001 - fronteira da API do módulo
        return _result(False, action, f"Erro inesperado ao obter diretório atual: {exc}", None, str(exc))


def change_cwd(path: str) -> dict[str, Any]:
    """Altera o diretório de trabalho atual (com validação)."""
    action = "change_cwd"
    try:
        if not _is_non_empty_string(path):
            return _result(False, action, "Caminho vazio ou inválido.", None, "invalid_path")

        target = _normalize_path(path)
        if not os.path.exists(target):
            return _result(False, action, f"Caminho não encontrado: {target}", {"path": target}, "not_found")
        if not os.path.isdir(target):
            return _result(False, action, f"O caminho não é um diretório: {target}", {"path": target}, "not_directory")

        os.chdir(target)
        current = os.getcwd()
        return _result(True, action, f"Diretório atual alterado para: {current}", {"path": current}, None)
    except PermissionError as exc:
        return _result(False, action, f"Sem permissão para mudar diretório: {exc}", {"path": path}, str(exc))
    except OSError as exc:
        return _result(False, action, f"Falha ao mudar diretório: {exc}", {"path": path}, str(exc))
    except Exception as exc:  # noqa: BLE001 - fronteira da API do módulo
        return _result(False, action, f"Erro inesperado ao mudar diretório: {exc}", {"path": path}, str(exc))


def file_info(path: str) -> dict[str, Any]:
    """Retorna metadados básicos de um ficheiro/pasta."""
    action = "file_info"
    try:
        if not _is_non_empty_string(path):
            return _result(False, action, "Caminho vazio ou inválido.", None, "invalid_path")

        target = _normalize_path(path)
        if not os.path.lexists(target):
            return _result(False, action, f"Caminho não encontrado: {target}", {"path": target}, "not_found")

        st = os.lstat(target)
        is_link = os.path.islink(target)
        is_dir = os.path.isdir(target)
        is_file = os.path.isfile(target)
        if is_link:
            entry_type = "symlink"
        elif is_dir:
            entry_type = "dir"
        elif is_file:
            entry_type = "file"
        else:
            entry_type = "other"

        data = {
            "path": target,
            "name": os.path.basename(target) or target,
            "type": entry_type,
            "size": st.st_size,
            "created": st.st_ctime,
            "modified": st.st_mtime,
            "accessed": st.st_atime,
            "is_file": is_file,
            "is_dir": is_dir,
            "is_symlink": is_link,
            "extension": os.path.splitext(target)[1].lower() if is_file else "",
        }
        return _result(True, action, f"Info obtida: {target}", data, None)
    except PermissionError as exc:
        return _result(False, action, f"Sem permissão para ler info: {exc}", {"path": path}, str(exc))
    except OSError as exc:
        return _result(False, action, f"Falha ao obter info: {exc}", {"path": path}, str(exc))
    except Exception as exc:  # noqa: BLE001 - fronteira da API do módulo
        return _result(False, action, f"Erro inesperado ao obter info: {exc}", {"path": path}, str(exc))
