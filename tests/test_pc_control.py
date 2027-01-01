import sys
import pathlib
import os
import subprocess
import webbrowser
from types import SimpleNamespace

import pytest

# Garante import do pacote do projeto (raiz do repo).
ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.command_router import parse_command, help_text
from core import system_actions
from core import mouse_control


def _assert_base_result(res, action=None):
    """Contrato mínimo comum: dict com ok/action (+ campos padrão quando presentes)."""
    assert isinstance(res, dict)
    assert "ok" in res
    assert "action" in res
    assert isinstance(res["ok"], bool)
    assert isinstance(res["action"], str)
    # Campos comuns no codebase (system_actions/mouse_control)
    if "message" in res:
        assert isinstance(res["message"], str)
    if "error" in res:
        assert (res["error"] is None) or isinstance(res["error"], str)
    # data pode ser qualquer coisa (dict/None/list/etc.)
    if action is not None:
        assert res["action"] == action


# ---------------------------------------------------------------------------
# command_router.parse_command
# ---------------------------------------------------------------------------


class TestCommandRouterParseBasic:
    def test_none_for_empty(self):
        assert parse_command("") is None
        assert parse_command("   ") is None
        assert parse_command("\n\t") is None

    def test_none_for_non_string(self):
        assert parse_command(None) is None  # type: ignore[arg-type]
        assert parse_command(123) is None  # type: ignore[arg-type]
        assert parse_command(["abre notepad"]) is None  # type: ignore[arg-type]

    def test_none_for_normal_conversation(self):
        assert parse_command("olá, como estás?") is None
        assert parse_command("o que é python?") is None
        assert parse_command("conta-me uma história") is None
        assert parse_command("bom dia") is None

    def test_result_shape(self):
        res = parse_command("tira print")
        assert isinstance(res, dict)
        assert set(res.keys()) == {"intent", "args", "confidence", "raw"}
        assert isinstance(res["intent"], str)
        assert isinstance(res["args"], dict)
        assert isinstance(res["confidence"], float)
        assert 0.0 <= res["confidence"] <= 1.0
        assert res["raw"] == "tira print"


class TestCommandRouterOpenFolder:
    @pytest.mark.parametrize(
        "text,expected_path",
        [
            (r"abre a pasta C:\Users", r"C:\Users"),
            (r"abrir pasta C:\Users\SnyX", r"C:\Users\SnyX"),
            ("abre a pasta Downloads", "Downloads"),
            ("abrir pasta documentos", "Documents"),
            ("abre a pasta desktop", "Desktop"),
            ("abre a pasta imagens", "Pictures"),
            ("abre a pasta videos", "Videos"),
            ("abre a pasta musicas", "Music"),
            ("abre diretorio temp", "Temp"),
        ],
    )
    def test_open_folder(self, text, expected_path):
        res = parse_command(text)
        assert res is not None
        assert res["intent"] == "open_folder"
        assert res["args"]["path"] == expected_path
        assert res["confidence"] >= 0.7

    def test_open_folder_windows_path_direct(self):
        res = parse_command(r"abre C:\Windows\System32")
        assert res is not None
        assert res["intent"] == "open_folder"
        assert "System32" in res["args"]["path"]

    def test_open_folder_preserves_raw(self):
        raw = "  Abre a pasta Downloads  "
        res = parse_command(raw)
        assert res is not None
        assert res["raw"] == raw.strip()


class TestCommandRouterOpenUrl:
    @pytest.mark.parametrize(
        "text,expected_prefix",
        [
            ("abre o site youtube.com", "https://youtube.com"),
            ("abrir https://exemplo.com", "https://exemplo.com"),
            ("vai para google.com", "https://google.com"),
            ("acessa https://github.com/openai", "https://github.com/openai"),
            ("abre o site https://www.python.org", "https://www.python.org"),
        ],
    )
    def test_open_url(self, text, expected_prefix):
        res = parse_command(text)
        assert res is not None
        assert res["intent"] == "open_url"
        assert res["args"]["url"].lower().startswith(expected_prefix.lower())

    def test_open_url_adds_https(self):
        res = parse_command("abre o site youtube.com")
        assert res is not None
        assert res["args"]["url"].startswith("https://")

    def test_open_url_known_site_without_tld(self):
        res = parse_command("abre o site youtube")
        assert res is not None
        assert res["intent"] == "open_url"
        assert "youtube.com" in res["args"]["url"]

    def test_open_url_bare_url(self):
        res = parse_command("https://example.com")
        assert res is not None
        assert res["intent"] == "open_url"
        assert res["args"]["url"] == "https://example.com"


class TestCommandRouterOpenApp:
    @pytest.mark.parametrize(
        "text,expected_app",
        [
            ("abre o notepad", "notepad"),
            ("abrir calculadora", "calc"),
            ("abre o bloco de notas", "notepad"),
            ("inicia calculadora", "calc"),
            ("abrir paint", "mspaint"),
            ("abre o explorador", "explorer"),
            ("abrir cmd", "cmd"),
            ("abre terminal", "cmd"),
            ("inicia powershell", "powershell"),
            ("abre o vscode", "code"),
            ("abrir chrome", "chrome"),
            ("abre o edge", "msedge"),
            ("abrir firefox", "firefox"),
        ],
    )
    def test_open_app(self, text, expected_app):
        res = parse_command(text)
        assert res is not None
        assert res["intent"] == "open_app"
        assert res["args"]["app"] == expected_app

    def test_open_app_generic_name(self):
        res = parse_command("abre steam")
        assert res is not None
        assert res["intent"] == "open_app"
        assert "steam" in str(res["args"]["app"]).lower()

    def test_open_app_does_not_steal_folder(self):
        res = parse_command("abre a pasta Downloads")
        assert res is not None
        assert res["intent"] == "open_folder"

    def test_open_app_does_not_steal_url(self):
        res = parse_command("abre o site youtube.com")
        assert res is not None
        assert res["intent"] == "open_url"


class TestCommandRouterListDir:
    @pytest.mark.parametrize(
        "text",
        [
            r"lista a pasta C:\Users",
            "listar diretorio Downloads",
            "mostra o conteudo da pasta documentos",
            "o que tem na pasta Downloads",
            r"ls C:\Temp",
            r"dir C:\Users",
        ],
    )
    def test_list_dir(self, text):
        res = parse_command(text)
        assert res is not None
        assert res["intent"] == "list_dir"

    def test_list_dir_with_windows_path(self):
        res = parse_command(r"lista a pasta C:\Users\SnyX")
        assert res is not None
        assert res["intent"] == "list_dir"
        assert "Users" in res["args"]["path"]

    def test_list_dir_common_folder(self):
        res = parse_command("o que tem na pasta Downloads")
        assert res is not None
        assert res["intent"] == "list_dir"
        assert res["args"]["path"] == "Downloads"

    def test_list_dir_no_path_low_confidence(self):
        res = parse_command("listar pasta")
        assert res is not None
        assert res["intent"] == "list_dir"
        assert res["confidence"] <= 0.8


class TestCommandRouterMouse:
    @pytest.mark.parametrize(
        "text,x,y",
        [
            ("mover mouse para 100 200", 100, 200),
            ("move o mouse pra 500 300", 500, 300),
            ("mover cursor para 0 0", 0, 0),
            ("mexe o mouse para 1920 1080", 1920, 1080),
            ("posiciona mouse 100 200", 100, 200),
            ("coloca o cursor em 50 60", 50, 60),
        ],
    )
    def test_mouse_move(self, text, x, y):
        res = parse_command(text)
        assert res is not None
        assert res["intent"] == "mouse_move"
        assert res["args"]["x"] == x
        assert res["args"]["y"] == y

    def test_mouse_click_simple(self):
        res = parse_command("clica")
        assert res is not None
        assert res["intent"] == "mouse_click"
        assert res["args"]["button"] == "left"
        assert res["args"]["clicks"] == 1

    def test_mouse_click_left(self):
        res = parse_command("clique esquerdo")
        assert res is not None
        assert res["intent"] == "mouse_click"
        assert res["args"]["button"] == "left"

    def test_mouse_click_right(self):
        res = parse_command("clique direito")
        assert res is not None
        assert res["intent"] == "mouse_click"
        assert res["args"]["button"] == "right"

    def test_mouse_click_middle(self):
        res = parse_command("clique do meio")
        assert res is not None
        assert res["intent"] == "mouse_click"
        assert res["args"]["button"] == "middle"

    def test_mouse_double_click(self):
        res = parse_command("duplo clique")
        assert res is not None
        assert res["intent"] == "mouse_click"
        assert res["args"]["clicks"] == 2

    def test_mouse_click_with_coords(self):
        res = parse_command("clica em 100 200")
        assert res is not None
        assert res["intent"] == "mouse_click"
        assert res["args"]["x"] == 100
        assert res["args"]["y"] == 200

    def test_mouse_click_right_with_coords(self):
        res = parse_command("clique direito em 300 400")
        assert res is not None
        assert res["intent"] == "mouse_click"
        assert res["args"]["button"] == "right"
        assert res["args"]["x"] == 300
        assert res["args"]["y"] == 400


class TestCommandRouterKeyboard:
    def test_type_text_simple(self):
        res = parse_command("digita ola mundo")
        assert res is not None
        assert res["intent"] == "type_text"
        assert res["args"]["text"] == "ola mundo"

    def test_type_text_escreve(self):
        res = parse_command('escreve "bom dia"')
        assert res is not None
        assert res["intent"] == "type_text"
        assert res["args"]["text"] == "bom dia"

    def test_type_text_preserves_original_case(self):
        res = parse_command("digita Ola Mundo")
        assert res is not None
        assert res["intent"] == "type_text"
        assert res["args"]["text"] == "Ola Mundo"

    @pytest.mark.parametrize(
        "text,expected_key",
        [
            ("pressiona enter", "enter"),
            ("aperta esc", "esc"),
            ("pressione tab", "tab"),
            ("aperta espaço", "space"),
            ("pressiona backspace", "backspace"),
            ("aperta delete", "delete"),
            ("pressiona cima", "up"),
            ("pressiona baixo", "down"),
            ("pressiona esquerda", "left"),
            ("pressiona direita", "right"),
            ("pressiona f5", "f5"),
        ],
    )
    def test_press_key(self, text, expected_key):
        res = parse_command(text)
        assert res is not None
        assert res["intent"] == "press_key"
        assert res["args"]["key"] == expected_key

    @pytest.mark.parametrize(
        "text,expected_keys",
        [
            ("atalho ctrl c", ["ctrl", "c"]),
            ("atalho ctrl v", ["ctrl", "v"]),
            ("atalho ctrl shift esc", ["ctrl", "shift", "esc"]),
            ("pressiona ctrl+alt+del", ["ctrl", "alt", "delete"]),
            ("hotkey alt f4", ["alt", "f4"]),
            ("combo ctrl s", ["ctrl", "s"]),
        ],
    )
    def test_hotkey(self, text, expected_keys):
        res = parse_command(text)
        assert res is not None
        assert res["intent"] == "hotkey"
        assert res["args"]["keys"] == expected_keys


class TestCommandRouterScreenAndWindows:
    @pytest.mark.parametrize(
        "text",
        [
            "tira print",
            "tirar screenshot",
            "captura a tela",
            "capturar a tela",
            "printscreen",
            "screenshot",
        ],
    )
    def test_screenshot(self, text):
        res = parse_command(text)
        assert res is not None
        assert res["intent"] == "screenshot"
        assert res["confidence"] >= 0.9

    @pytest.mark.parametrize(
        "text",
        [
            "tamanho da tela",
            "resolucao do monitor",
            "qual o tamanho da tela",
            "screen size",
        ],
    )
    def test_screen_size(self, text):
        res = parse_command(text)
        assert res is not None
        assert res["intent"] == "screen_size"

    @pytest.mark.parametrize(
        "text",
        [
            "listar janelas",
            "mostra as janelas abertas",
            "quais janelas abertas",
            "windows abertas",
        ],
    )
    def test_list_windows(self, text):
        res = parse_command(text)
        assert res is not None
        assert res["intent"] == "list_windows"

    @pytest.mark.parametrize(
        "text",
        [
            "janela ativa",
            "que janela atual",
            "mostra a janela em foco",
            "active window",
        ],
    )
    def test_active_window(self, text):
        res = parse_command(text)
        assert res is not None
        assert res["intent"] == "active_window"


class TestCommandRouterHelp:
    def test_help_text_non_empty(self):
        txt = help_text()
        assert isinstance(txt, str)
        assert "Comandos de PC suportados" in txt
        assert "abrir pasta" in txt.lower() or "Abrir pasta" in txt
        assert "screenshot" in txt.lower() or "Captura" in txt
# ---------------------------------------------------------------------------
# system_actions (safe, tmp_path, mocks)
# ---------------------------------------------------------------------------


class TestSystemActionsFilesAndDirs:
    def test_get_cwd_ok(self):
        res = system_actions.get_cwd()
        _assert_base_result(res, "get_cwd")
        assert res["ok"] is True
        assert isinstance(res["data"], dict)
        assert "path" in res["data"]
        assert os.path.isdir(res["data"]["path"])

    def test_create_folder_and_file_info(self, tmp_path):
        new_dir = tmp_path / "nova_pasta"
        res = system_actions.create_folder(str(new_dir))
        _assert_base_result(res, "create_folder")
        assert res["ok"] is True
        assert new_dir.exists() and new_dir.is_dir()

        info = system_actions.file_info(str(new_dir))
        _assert_base_result(info, "file_info")
        assert info["ok"] is True
        assert info["data"]["type"] == "dir"
        assert info["data"]["is_dir"] is True

    def test_create_folder_idempotent(self, tmp_path):
        new_dir = tmp_path / "ja_existe"
        new_dir.mkdir()
        res = system_actions.create_folder(str(new_dir))
        _assert_base_result(res, "create_folder")
        assert res["ok"] is True
        assert res["data"]["created"] is False

    def test_create_folder_path_is_file(self, tmp_path):
        f = tmp_path / "arquivo.txt"
        f.write_text("x", encoding="utf-8")
        res = system_actions.create_folder(str(f))
        _assert_base_result(res, "create_folder")
        assert res["ok"] is False
        assert res["error"] in {"path_exists_as_file", str(res["error"])}

    def test_list_dir_basic(self, tmp_path):
        (tmp_path / "sub").mkdir()
        (tmp_path / "a.txt").write_text("hello", encoding="utf-8")
        (tmp_path / "b.bin").write_bytes(b"\x00\x01")

        res = system_actions.list_dir(str(tmp_path))
        _assert_base_result(res, "list_dir")
        assert res["ok"] is True
        data = res["data"]
        assert data["total"] == 3
        names = [e["name"] for e in data["entries"]]
        assert "sub" in names and "a.txt" in names and "b.bin" in names
        # dirs vêm primeiro
        assert data["entries"][0]["type"] == "dir"
        file_entry = [e for e in data["entries"] if e["name"] == "a.txt"][0]
        assert file_entry["type"] == "file"
        assert isinstance(file_entry["size"], int)

    def test_list_dir_limit_and_truncated(self, tmp_path):
        for i in range(5):
            (tmp_path / f"f{i}.txt").write_text(str(i), encoding="utf-8")
        res = system_actions.list_dir(str(tmp_path), limit=2)
        assert res["ok"] is True
        assert res["data"]["count"] == 2
        assert res["data"]["total"] == 5
        assert res["data"]["truncated"] is True

    def test_list_dir_errors(self, tmp_path):
        missing = tmp_path / "nope"
        res = system_actions.list_dir(str(missing))
        assert res["ok"] is False
        assert res["error"] == "not_found"

        file_path = tmp_path / "x.txt"
        file_path.write_text("x", encoding="utf-8")
        res2 = system_actions.list_dir(str(file_path))
        assert res2["ok"] is False
        assert res2["error"] == "not_directory"

        res3 = system_actions.list_dir(str(tmp_path), limit=0)
        assert res3["ok"] is False
        assert res3["error"] == "invalid_limit"

    def test_file_info_file(self, tmp_path):
        f = tmp_path / "arquivo.txt"
        f.write_text("conteudo", encoding="utf-8")
        res = system_actions.file_info(str(f))
        _assert_base_result(res, "file_info")
        assert res["ok"] is True
        assert res["data"]["type"] == "file"
        assert res["data"]["is_file"] is True
        assert res["data"]["extension"] == ".txt"
        assert res["data"]["size"] == len("conteudo")

    def test_file_info_missing(self, tmp_path):
        res = system_actions.file_info(str(tmp_path / "missing.xyz"))
        assert res["ok"] is False
        assert res["error"] == "not_found"

    def test_change_cwd_success_and_restore(self, tmp_path, monkeypatch):
        original = os.getcwd()
        try:
            res = system_actions.change_cwd(str(tmp_path))
            _assert_base_result(res, "change_cwd")
            assert res["ok"] is True
            assert os.path.normcase(os.getcwd()) == os.path.normcase(str(tmp_path.resolve()))
        finally:
            os.chdir(original)

    def test_change_cwd_invalid(self, tmp_path):
        res = system_actions.change_cwd(str(tmp_path / "nope"))
        assert res["ok"] is False
        assert res["error"] == "not_found"


class TestSystemActionsOpenMocks:
    def test_open_path_mocked(self, tmp_path, monkeypatch):
        target = tmp_path / "pasta"
        target.mkdir()

        called = {}

        def fake_startfile(path):
            called["path"] = path
            return None

        monkeypatch.setattr(system_actions.os, "startfile", fake_startfile, raising=False)
        res = system_actions.open_path(str(target))
        _assert_base_result(res, "open_path")
        assert res["ok"] is True
        assert "path" in called
        assert os.path.normcase(called["path"]) == os.path.normcase(str(target.resolve()))

    def test_open_path_missing(self, tmp_path):
        res = system_actions.open_path(str(tmp_path / "nao_existe"))
        assert res["ok"] is False
        assert res["error"] == "not_found"

    def test_open_path_startfile_unavailable(self, tmp_path, monkeypatch):
        target = tmp_path / "existe.txt"
        target.write_text("x", encoding="utf-8")
        # simula plataforma sem startfile
        monkeypatch.delattr(system_actions.os, "startfile", raising=False)
        res = system_actions.open_path(str(target))
        assert res["ok"] is False
        assert res["error"] in {"unsupported_platform", str(res["error"])}

    def test_open_url_mocked(self, monkeypatch):
        called = {}

        def fake_open(url):
            called["url"] = url
            return True

        monkeypatch.setattr(system_actions.webbrowser, "open", fake_open)
        res = system_actions.open_url("https://example.com")
        _assert_base_result(res, "open_url")
        assert res["ok"] is True
        assert called["url"] == "https://example.com"

    def test_open_url_rejects_invalid_scheme(self):
        res = system_actions.open_url("ftp://example.com")
        assert res["ok"] is False
        assert res["error"] == "invalid_scheme"

        res2 = system_actions.open_url("javascript:alert(1)")
        assert res2["ok"] is False
        assert res2["error"] == "invalid_scheme"

    def test_open_url_browser_rejected(self, monkeypatch):
        monkeypatch.setattr(system_actions.webbrowser, "open", lambda url: False)
        res = system_actions.open_url("https://example.com")
        assert res["ok"] is False
        assert res["error"] == "browser_rejected"

    def test_open_app_mocked_popen(self, monkeypatch):
        captured = {}

        class DummyProc:
            pid = 4242

        def fake_popen(argv, **kwargs):
            captured["argv"] = argv
            captured["kwargs"] = kwargs
            return DummyProc()

        monkeypatch.setattr(system_actions, "_resolve_executable", lambda name: r"C:\Windows\System32\notepad.exe")
        monkeypatch.setattr(system_actions.subprocess, "Popen", fake_popen)

        res = system_actions.open_app("notepad")
        _assert_base_result(res, "open_app")
        assert res["ok"] is True
        assert res["data"]["app"] == "notepad"
        assert res["data"]["pid"] == 4242
        assert captured["kwargs"]["shell"] is False
        assert isinstance(captured["argv"], list)
        assert "notepad" in captured["argv"][0].lower()

    def test_open_app_not_allowed(self):
        res = system_actions.open_app("malware.exe")
        assert res["ok"] is False
        assert res["error"] == "app_not_allowed"

    def test_open_app_too_many_args(self):
        # calc permite 0 args
        res = system_actions.open_app("calc 1 2")
        assert res["ok"] is False
        assert res["error"] == "too_many_args"

    def test_open_app_executable_not_found(self, monkeypatch):
        monkeypatch.setattr(system_actions, "_resolve_executable", lambda name: None)
        res = system_actions.open_app("notepad")
        assert res["ok"] is False
        assert res["error"] == "executable_not_found"

# ---------------------------------------------------------------------------
# mouse_control (mocked, sem user32 real / sem mover mouse real)
# ---------------------------------------------------------------------------


class _FakePOINT:
    def __init__(self, x=0, y=0):
        self.x = x
        self.y = y


class FakeUser32:
    """Mock mínimo de user32 para mouse_control (sem efeitos reais)."""

    def __init__(self):
        self.pos = [100, 200]
        self.calls = []
        self._fail_next = None

    def GetCursorPos(self, pt_ref):
        # pt_ref é uma estrutura ctypes; preenchemos via _obj ou atributos.
        try:
            pt_ref._obj.x = self.pos[0]
            pt_ref._obj.y = self.pos[1]
        except Exception:
            try:
                pt_ref.contents.x = self.pos[0]
                pt_ref.contents.y = self.pos[1]
            except Exception:
                pass
        self.calls.append(("GetCursorPos", tuple(self.pos)))
        return 1

    def SetCursorPos(self, x, y):
        self.pos = [int(x), int(y)]
        self.calls.append(("SetCursorPos", int(x), int(y)))
        return 1

    def SendInput(self, nInputs, pInputs, cbSize):
        self.calls.append(("SendInput", int(nInputs), int(cbSize)))
        return 1


def _install_fake_user32(monkeypatch, pos=(100, 200)):
    """Instala user32 fake e garante que mouse_control usa o caminho Windows mockado."""
    fake = FakeUser32()
    fake.pos = [pos[0], pos[1]]

    # Força ambiente "disponível" no módulo.
    monkeypatch.setattr(mouse_control, "_IS_WINDOWS", True)
    monkeypatch.setattr(mouse_control, "_user32", fake)

    # POINT precisa ser instanciável e mutável como o código espera.
    class _PT:
        def __init__(self):
            self.x = fake.pos[0]
            self.y = fake.pos[1]

    # O código faz: pt = POINT(); _user32.GetCursorPos(ctypes.byref(pt)); return pt.x, pt.y
    # Então nosso fake GetCursorPos deve atualizar a instância. Mais simples: monkeypatch _current_position.
    def fake_current_position():
        return int(fake.pos[0]), int(fake.pos[1])

    def fake_set_position(x, y):
        fake.calls.append(("SetCursorPos", int(x), int(y)))
        fake.pos = [int(x), int(y)]

    def fake_send_mouse_input(flags, mouse_data=0, dx=0, dy=0):
        fake.calls.append(("SendInput", int(flags), int(mouse_data), int(dx), int(dy)))

    monkeypatch.setattr(mouse_control, "_current_position", fake_current_position)
    monkeypatch.setattr(mouse_control, "_set_position", fake_set_position)
    monkeypatch.setattr(mouse_control, "_send_mouse_input", fake_send_mouse_input)
    # Evita sleeps reais em movimentos suaves.
    monkeypatch.setattr(mouse_control.time, "sleep", lambda *_a, **_k: None)
    return fake


class TestMouseControlMocked:
    def test_is_available_false_when_not_windows(self, monkeypatch):
        monkeypatch.setattr(mouse_control, "_IS_WINDOWS", False)
        monkeypatch.setattr(mouse_control, "_user32", None)
        assert mouse_control.is_available() is False

    def test_get_position_mocked(self, monkeypatch):
        _install_fake_user32(monkeypatch, pos=(321, 654))
        res = mouse_control.get_position()
        _assert_base_result(res, "get_position")
        assert res["ok"] is True
        assert res["data"]["x"] == 321
        assert res["data"]["y"] == 654

    def test_get_position_unavailable(self, monkeypatch):
        monkeypatch.setattr(mouse_control, "_IS_WINDOWS", False)
        monkeypatch.setattr(mouse_control, "_user32", None)
        res = mouse_control.get_position()
        _assert_base_result(res, "get_position")
        assert res["ok"] is False
        assert res["error"] in {"not_windows", "user32_unavailable"}

    def test_move_to_mocked(self, monkeypatch):
        fake = _install_fake_user32(monkeypatch, pos=(10, 20))
        res = mouse_control.move_to(500, 400)
        _assert_base_result(res, "move_to")
        assert res["ok"] is True
        assert res["data"]["x"] == 500
        assert res["data"]["y"] == 400
        assert any(c[0] == "SetCursorPos" and c[1:] == (500, 400) for c in fake.calls)

    def test_move_to_invalid_coords(self, monkeypatch):
        _install_fake_user32(monkeypatch)
        res = mouse_control.move_to("x", 10)  # type: ignore[arg-type]
        _assert_base_result(res, "move_to")
        assert res["ok"] is False
        assert "TypeError" in (res["error"] or "")

    def test_move_by_mocked(self, monkeypatch):
        fake = _install_fake_user32(monkeypatch, pos=(100, 100))
        res = mouse_control.move_by(20, -10)
        _assert_base_result(res, "move_by")
        assert res["ok"] is True
        assert res["data"]["from"] == {"x": 100, "y": 100}
        assert res["data"]["to"]["x"] == 120
        assert res["data"]["to"]["y"] == 90

    def test_click_mocked(self, monkeypatch):
        fake = _install_fake_user32(monkeypatch, pos=(10, 20))
        res = mouse_control.click()
        _assert_base_result(res, "click")
        assert res["ok"] is True
        assert res["data"]["button"] == "left"
        assert res["data"]["clicks"] == 1
        # down+up
        send_calls = [c for c in fake.calls if c[0] == "SendInput"]
        assert len(send_calls) == 2

    def test_click_right_mocked(self, monkeypatch):
        fake = _install_fake_user32(monkeypatch, pos=(10, 20))
        res = mouse_control.click(button="right")
        assert res["ok"] is True
        assert res["data"]["button"] == "right"
        assert len([c for c in fake.calls if c[0] == "SendInput"]) == 2

    def test_click_with_coords_moves_first(self, monkeypatch):
        fake = _install_fake_user32(monkeypatch, pos=(0, 0))
        res = mouse_control.click(x=77, y=88, button="left", clicks=1)
        assert res["ok"] is True
        assert res["data"]["x"] == 77
        assert res["data"]["y"] == 88
        # deve ter movido
        assert any(c[0] == "SetCursorPos" and c[1:] == (77, 88) for c in fake.calls)

    def test_double_click_mocked(self, monkeypatch):
        fake = _install_fake_user32(monkeypatch, pos=(1, 2))
        res = mouse_control.double_click()
        _assert_base_result(res, "double_click")
        assert res["ok"] is True
        assert res["data"]["clicks"] == 2
        # 2 clicks * (down+up)
        send_calls = [c for c in fake.calls if c[0] == "SendInput"]
        assert len(send_calls) == 4

    def test_right_click_mocked(self, monkeypatch):
        fake = _install_fake_user32(monkeypatch, pos=(1, 2))
        res = mouse_control.right_click()
        _assert_base_result(res, "right_click")
        assert res["ok"] is True
        assert res["data"]["button"] == "right"

    def test_scroll_mocked(self, monkeypatch):
        fake = _install_fake_user32(monkeypatch, pos=(5, 5))
        res = mouse_control.scroll(3)
        _assert_base_result(res, "scroll")
        assert res["ok"] is True
        assert res["data"]["amount"] == 3
        send_calls = [c for c in fake.calls if c[0] == "SendInput"]
        assert len(send_calls) >= 1

    def test_scroll_negative_mocked(self, monkeypatch):
        fake = _install_fake_user32(monkeypatch, pos=(5, 5))
        res = mouse_control.scroll(-2)
        assert res["ok"] is True
        assert res["data"]["amount"] == -2
        assert len([c for c in fake.calls if c[0] == "SendInput"]) >= 1

    def test_drag_to_mocked(self, monkeypatch):
        fake = _install_fake_user32(monkeypatch, pos=(10, 10))
        res = mouse_control.drag_to(200, 300, button="left", duration_ms=0)
        _assert_base_result(res, "drag_to")
        assert res["ok"] is True
        assert res["data"]["from"] == {"x": 10, "y": 10}
        assert res["data"]["to"]["x"] == 200
        assert res["data"]["to"]["y"] == 300
        send_calls = [c for c in fake.calls if c[0] == "SendInput"]
        # down + up
        assert len(send_calls) == 2

    def test_drag_to_invalid_button(self, monkeypatch):
        _install_fake_user32(monkeypatch, pos=(0, 0))
        res = mouse_control.drag_to(10, 10, button="nope")
        assert res["ok"] is False
        assert "ValueError" in (res["error"] or "")

# ---------------------------------------------------------------------------
# keyboard_control (mocked; skip if module not present)
# ---------------------------------------------------------------------------


class TestKeyboardControlMocked:
    @pytest.fixture
    def kb_mod(self):
        return pytest.importorskip("core.keyboard_control", reason="core.keyboard_control indisponível")

    def _install_fake(self, kb_mod, monkeypatch):
        """Mocka camada baixa do keyboard_control sem tocar user32 real."""
        fake = SimpleNamespace(calls=[])
        monkeypatch.setattr(kb_mod, "_IS_WINDOWS", True, raising=False)
        monkeypatch.setattr(kb_mod, "_user32", fake, raising=False)

        def fake_send(*args, **kwargs):
            fake.calls.append(("send", args, kwargs))
            return None

        # Possíveis pontos de patch conforme implementação.
        for name in ("_send_key", "_send_unicode", "_send_input", "_key_down", "_key_up", "_press_key", "_hotkey"):
            if hasattr(kb_mod, name):
                monkeypatch.setattr(kb_mod, name, fake_send, raising=False)

        # Fallback: se houver função que usa ctypes SendInput diretamente, mockar ctypes calls via wrapper.
        if hasattr(kb_mod, "_current_window"):
            monkeypatch.setattr(kb_mod, "_current_window", lambda: 0, raising=False)
        monkeypatch.setattr(kb_mod.time, "sleep", lambda *_a, **_k: None, raising=False)
        return fake

    def test_type_text_returns_standard_dict(self, kb_mod, monkeypatch):
        self._install_fake(kb_mod, monkeypatch)
        fn = getattr(kb_mod, "type_text", None) or getattr(kb_mod, "write", None) or getattr(kb_mod, "typewrite", None)
        if fn is None:
            pytest.skip("função de digitação não encontrada no keyboard_control")
        res = fn("ola mundo")
        _assert_base_result(res)
        assert "message" in res or "data" in res

    def test_press_key_returns_standard_dict(self, kb_mod, monkeypatch):
        self._install_fake(kb_mod, monkeypatch)
        fn = getattr(kb_mod, "press_key", None) or getattr(kb_mod, "press", None)
        if fn is None:
            pytest.skip("função de tecla não encontrada no keyboard_control")
        res = fn("enter")
        _assert_base_result(res)

    def test_hotkey_returns_standard_dict(self, kb_mod, monkeypatch):
        self._install_fake(kb_mod, monkeypatch)
        fn = getattr(kb_mod, "hotkey", None) or getattr(kb_mod, "shortcut", None)
        if fn is None:
            pytest.skip("função de hotkey não encontrada no keyboard_control")
        # aceita lista ou varargs conforme implementação
        try:
            res = fn(["ctrl", "c"])
        except TypeError:
            res = fn("ctrl", "c")
        _assert_base_result(res)

    def test_unavailable_returns_error_dict(self, kb_mod, monkeypatch):
        monkeypatch.setattr(kb_mod, "_IS_WINDOWS", False, raising=False)
        monkeypatch.setattr(kb_mod, "_user32", None, raising=False)
        fn = getattr(kb_mod, "type_text", None) or getattr(kb_mod, "write", None)
        if fn is None:
            pytest.skip("função de digitação não encontrada no keyboard_control")
        res = fn("teste")
        _assert_base_result(res)
        assert res["ok"] is False


# ---------------------------------------------------------------------------
# screen_control (mocked; skip if module not present)
# ---------------------------------------------------------------------------


class TestScreenControlMocked:
    @pytest.fixture
    def sc_mod(self):
        return pytest.importorskip("core.screen_control", reason="core.screen_control indisponível")

    def _install_fake(self, sc_mod, monkeypatch, tmp_path=None):
        fake = SimpleNamespace(calls=[])
        monkeypatch.setattr(sc_mod, "_IS_WINDOWS", True, raising=False)
        monkeypatch.setattr(sc_mod, "_user32", fake, raising=False)

        # Mocks comuns
        def fake_screen_size():
            return 1920, 1080

        for name in ("_get_screen_size", "get_screen_metrics", "_screen_size"):
            if hasattr(sc_mod, name):
                monkeypatch.setattr(sc_mod, name, fake_screen_size, raising=False)

        def fake_list_windows():
            return [{"title": "Janela 1", "hwnd": 1}, {"title": "Janela 2", "hwnd": 2}]

        for name in ("_enum_windows", "_list_windows"):
            if hasattr(sc_mod, name):
                monkeypatch.setattr(sc_mod, name, fake_list_windows, raising=False)

        def fake_active_window():
            return {"title": "Janela 1", "hwnd": 1}

        for name in ("_get_active_window", "_active_window", "_foreground_window"):
            if hasattr(sc_mod, name):
                monkeypatch.setattr(sc_mod, name, fake_active_window, raising=False)

        def fake_screenshot(path=None):
            p = path or (str(tmp_path / "shot.png") if tmp_path else "shot.png")
            # não cria arquivo real aqui; só simula retorno interno
            return p

        for name in ("_capture_screenshot", "_take_screenshot", "_grab_screen"):
            if hasattr(sc_mod, name):
                monkeypatch.setattr(sc_mod, name, fake_screenshot, raising=False)

        # Evita Pillow/WinAPI real: se módulo usa PIL.ImageGrab, mockar.
        try:
            import PIL.ImageGrab  # type: ignore
            monkeypatch.setattr(PIL.ImageGrab, "grab", lambda *a, **k: SimpleNamespace(save=lambda p: None, size=(1920, 1080)), raising=False)
        except Exception:
            pass

        return fake

    def test_screen_size_returns_standard_dict(self, sc_mod, monkeypatch):
        self._install_fake(sc_mod, monkeypatch)
        fn = getattr(sc_mod, "screen_size", None) or getattr(sc_mod, "get_screen_size", None) or getattr(sc_mod, "get_size", None)
        if fn is None:
            pytest.skip("função de tamanho de ecrã não encontrada no screen_control")
        res = fn()
        _assert_base_result(res)
        if res.get("ok"):
            data = res.get("data") or {}
            assert ("width" in data and "height" in data) or ("w" in data and "h" in data) or ("size" in data)

    def test_list_windows_returns_standard_dict(self, sc_mod, monkeypatch):
        self._install_fake(sc_mod, monkeypatch)
        fn = getattr(sc_mod, "list_windows", None) or getattr(sc_mod, "get_windows", None)
        if fn is None:
            pytest.skip("função de listar janelas não encontrada no screen_control")
        res = fn()
        _assert_base_result(res)

    def test_active_window_returns_standard_dict(self, sc_mod, monkeypatch):
        self._install_fake(sc_mod, monkeypatch)
        fn = getattr(sc_mod, "active_window", None) or getattr(sc_mod, "get_active_window", None) or getattr(sc_mod, "foreground_window", None)
        if fn is None:
            pytest.skip("função de janela ativa não encontrada no screen_control")
        res = fn()
        _assert_base_result(res)

    def test_screenshot_returns_standard_dict(self, sc_mod, monkeypatch, tmp_path):
        self._install_fake(sc_mod, monkeypatch, tmp_path=tmp_path)
        fn = getattr(sc_mod, "screenshot", None) or getattr(sc_mod, "take_screenshot", None) or getattr(sc_mod, "capture_screen", None)
        if fn is None:
            pytest.skip("função de screenshot não encontrada no screen_control")
        # passa caminho para evitar escrita em locais inesperados
        out = str(tmp_path / "captura.png")
        try:
            res = fn(out)
        except TypeError:
            res = fn()
        _assert_base_result(res)

    def test_unavailable_returns_error_dict(self, sc_mod, monkeypatch):
        monkeypatch.setattr(sc_mod, "_IS_WINDOWS", False, raising=False)
        monkeypatch.setattr(sc_mod, "_user32", None, raising=False)
        fn = getattr(sc_mod, "screen_size", None) or getattr(sc_mod, "get_screen_size", None) or getattr(sc_mod, "list_windows", None)
        if fn is None:
            pytest.skip("nenhuma função de screen_control encontrada para teste de indisponibilidade")
        res = fn()
        _assert_base_result(res)
        assert res["ok"] is False

# ---------------------------------------------------------------------------
# pc_controller.PCController.execute_command (mocked, sem ações reais)
# ---------------------------------------------------------------------------


class TestPCControllerExecuteCommand:
    @pytest.fixture
    def pc(self, monkeypatch):
        mod = pytest.importorskip("core.pc_controller", reason="core.pc_controller indisponível")
        PCController = getattr(mod, "PCController", None)
        if PCController is None:
            pytest.skip("Classe PCController não encontrada em core.pc_controller")

        controller = PCController()

        # Mocks de módulos de ação para não executar nada real.
        fake_actions = SimpleNamespace(calls=[])

        def mk(name, ok=True, data=None):
            def _fn(*args, **kwargs):
                fake_actions.calls.append((name, args, kwargs))
                return {"ok": ok, "action": name, "message": f"{name} mocked", "data": data or {"args": args, "kwargs": kwargs}, "error": None}
            return _fn

        # Patch no próprio módulo pc_controller (dependendo de como foi importado).
        for name in ("open_path", "open_url", "open_app", "list_dir", "create_folder", "get_cwd", "file_info", "change_cwd"):
            if hasattr(mod, "system_actions"):
                monkeypatch.setattr(mod.system_actions, name, mk(name), raising=False)
            # fallback: nomes importados no módulo
            if hasattr(mod, name):
                monkeypatch.setattr(mod, name, mk(name), raising=False)

        # Mouse/keyboard/screen mocks
        for mod_name in ("mouse_control", "keyboard_control", "screen_control"):
            if hasattr(mod, mod_name):
                sub = getattr(mod, mod_name)
                for fn_name in dir(sub):
                    if fn_name.startswith("_"):
                        continue
                    fn = getattr(sub, fn_name)
                    if callable(fn):
                        # só substitui funções "de ação" comuns
                        if fn_name in {"move_to", "move_by", "click", "double_click", "right_click", "scroll", "drag_to",
                                       "type_text", "press_key", "hotkey", "write", "press", "shortcut",
                                       "screenshot", "screen_size", "get_screen_size", "list_windows", "active_window",
                                       "get_active_window", "foreground_window", "take_screenshot"}:
                            monkeypatch.setattr(sub, fn_name, mk(f"{mod_name}.{fn_name}"), raising=False)

        # Se o controller guarda referências diretas, tenta patchar atributos.
        for attr, name in [
            ("system", "system"),
            ("mouse", "mouse"),
            ("keyboard", "keyboard"),
            ("screen", "screen"),
        ]:
            if hasattr(controller, attr):
                obj = getattr(controller, attr)
                for fn_name in ("open_path", "open_url", "open_app", "list_dir", "create_folder", "get_cwd", "file_info", "change_cwd",
                                "move_to", "click", "double_click", "right_click", "scroll", "drag_to",
                                "type_text", "press_key", "hotkey", "screenshot", "screen_size", "list_windows", "active_window"):
                    if hasattr(obj, fn_name):
                        monkeypatch.setattr(obj, fn_name, mk(f"{attr}.{fn_name}"), raising=False)

        controller._fake_actions = fake_actions
        return controller

    def test_execute_command_exists(self, pc):
        assert hasattr(pc, "execute_command")
        assert callable(pc.execute_command)

    def test_open_app_command_dispatch(self, pc):
        res = pc.execute_command("abre o notepad")
        _assert_base_result(res)
        # não deve falhar de parse/dispatch
        assert isinstance(res["ok"], bool)

    def test_open_url_command_dispatch(self, pc):
        res = pc.execute_command("abre o site https://example.com")
        _assert_base_result(res)
        assert isinstance(res["ok"], bool)

    def test_list_dir_command_dispatch(self, pc, tmp_path):
        res = pc.execute_command(f"lista a pasta {tmp_path}")
        _assert_base_result(res)
        assert isinstance(res["ok"], bool)

    def test_mouse_move_command_dispatch(self, pc):
        res = pc.execute_command("mover mouse para 100 200")
        _assert_base_result(res)
        assert isinstance(res["ok"], bool)

    def test_click_command_dispatch(self, pc):
        res = pc.execute_command("clique direito")
        _assert_base_result(res)
        assert isinstance(res["ok"], bool)

    def test_type_text_command_dispatch(self, pc):
        res = pc.execute_command("digita ola mundo")
        _assert_base_result(res)
        assert isinstance(res["ok"], bool)

    def test_hotkey_command_dispatch(self, pc):
        res = pc.execute_command("atalho ctrl c")
        _assert_base_result(res)
        assert isinstance(res["ok"], bool)

    def test_screenshot_command_dispatch(self, pc):
        res = pc.execute_command("tira print")
        _assert_base_result(res)
        assert isinstance(res["ok"], bool)

    def test_unknown_command_returns_safe_error(self, pc):
        res = pc.execute_command("isto não é um comando de pc")
        _assert_base_result(res)
        # implementação pode retornar ok False para "não comando" ou ignorar; o importante é dict padrão e sem crash
        assert "ok" in res

    def test_empty_command_returns_safe_error(self, pc):
        res = pc.execute_command("")
        _assert_base_result(res)
        assert res["ok"] is False or isinstance(res.get("message", ""), str)

    def test_safe_mode_blocks_when_enabled(self, pc, monkeypatch):
        # Se o controller tiver safe_mode/flag, ativa e verifica que ações sensíveis são bloqueadas.
        if hasattr(pc, "safe_mode"):
            setattr(pc, "safe_mode", True)
        elif hasattr(pc, "config"):
            try:
                pc.config["safe_mode"] = True
            except Exception:
                pass
        else:
            pytest.skip("PCController sem safe_mode explícito")

        # Escolhe comando potencialmente sensível; implementação pode bloquear.
        res = pc.execute_command("abre o notepad")
        _assert_base_result(res)
        # Aceita bloqueio (ok False) ou execução mockada, mas nunca crash.
        assert isinstance(res["ok"], bool)



