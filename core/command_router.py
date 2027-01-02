"""

command_router.py - Parser de comandos PT-BR para o controlador de PC do NEURA (Dia 3).



Stdlib-only. Nao executa acoes: apenas interpreta texto e retorna intenção estruturada.

"""



from __future__ import annotations



import re

import unicodedata

from typing import Any, Optional





# ---------------------------------------------------------------------------

# Normalizacao

# ---------------------------------------------------------------------------



def _strip_accents(text: str) -> str:

    """Remove acentos mantendo caracteres base."""

    nfkd = unicodedata.normalize("NFKD", text)

    return "".join(ch for ch in nfkd if not unicodedata.combining(ch))





def _normalize(text: str) -> str:

    """Lowercase, strip, colapsa espacos (preserva acentos)."""

    text = text.strip().lower()

    text = re.sub(r"\s+", " ", text)

    return text





def _norm_ascii(text: str) -> str:

    """Normaliza e remove acentos para matching tolerante."""

    return _strip_accents(_normalize(text))





def _collapse_ws(text: str) -> str:

    return re.sub(r"\s+", " ", text).strip()


# ---------------------------------------------------------------------------

# Helpers de extracao

# ---------------------------------------------------------------------------



_URL_RE = re.compile(

    r"(?P<url>"

    r"(?:https?://[^\s\"'<>]+)"

    r"|(?:www\.[^\s\"'<>]+)"

    r"|(?:[a-z0-9][a-z0-9\-]*(?:\.[a-z0-9][a-z0-9\-]*)+(?:/[^\s\"'<>]*)?)"

    r")",

    re.IGNORECASE,

)



_WIN_PATH_RE = re.compile(

    r"(?P<path>"

    r"(?:[A-Za-z]:[\\/][^\n\r\"'<>|]*)"          # C:\... ou C:/...

    r"|(?:\\\\[^\s\\]+\\[^\n\r\"'<>|]+)"           # \\server\share

    r"|(?:~[\\/][^\n\r\"'<>|]*)"                   # ~/...

    r")"

)



# Pastas comuns (nome -> caminho sugestivo; o executor real decide)

_COMMON_FOLDERS = {

    "downloads": "Downloads",

    "download": "Downloads",

    "documentos": "Documents",

    "documents": "Documents",

    "desktop": "Desktop",

    "area de trabalho": "Desktop",

    "imagens": "Pictures",

    "fotos": "Pictures",

    "pictures": "Pictures",

    "videos": "Videos",

    "musicas": "Music",

    "music": "Music",

    "home": "~",

    "usuario": "~",

    "user": "~",

    "temp": "Temp",

    "temporaria": "Temp",

}



# Apps comuns (alias normalizado -> nome canonico)

_COMMON_APPS = {

    "notepad": "notepad",

    "bloco de notas": "notepad",

    "calculadora": "calc",

    "calc": "calc",

    "paint": "mspaint",

    "mspaint": "mspaint",

    "cmd": "cmd",

    "terminal": "cmd",

    "prompt": "cmd",

    "powershell": "powershell",

    "explorer": "explorer",

    "explorador": "explorer",

    "explorador de arquivos": "explorer",

    "task manager": "taskmgr",

    "gerenciador de tarefas": "taskmgr",

    "taskmgr": "taskmgr",

    "control panel": "control",

    "painel de controle": "control",

    "configuracoes": "ms-settings:",

    "settings": "ms-settings:",

    "navegador": "browser",

    "browser": "browser",

    "chrome": "chrome",

    "edge": "msedge",

    "firefox": "firefox",

    "vscode": "code",

    "code": "code",

    "word": "winword",

    "excel": "excel",

}



# Teclas nomeadas (PT/EN -> nome canonico)

_KEY_ALIASES = {

    "enter": "enter",

    "return": "enter",

    "esc": "esc",

    "escape": "esc",

    "tab": "tab",

    "space": "space",

    "espaco": "space",

    "backspace": "backspace",

    "apagar": "backspace",

    "delete": "delete",

    "del": "delete",

    "up": "up",

    "cima": "up",

    "down": "down",

    "baixo": "down",

    "left": "left",

    "esquerda": "left",

    "right": "right",

    "direita": "right",

    "home": "home",

    "end": "end",

    "pageup": "pageup",

    "pagedown": "pagedown",

    "insert": "insert",

    "capslock": "capslock",

    "printscreen": "printscreen",

    "f1": "f1", "f2": "f2", "f3": "f3", "f4": "f4",

    "f5": "f5", "f6": "f6", "f7": "f7", "f8": "f8",

    "f9": "f9", "f10": "f10", "f11": "f11", "f12": "f12",

}



_MODIFIER_KEYS = {"ctrl", "control", "alt", "shift", "win", "windows", "super", "meta"}

_MODIFIER_CANON = {

    "ctrl": "ctrl", "control": "ctrl",

    "alt": "alt",

    "shift": "shift",

    "win": "win", "windows": "win", "super": "win", "meta": "win",

}





def _extract_url(text: str) -> Optional[str]:

    m = _URL_RE.search(text)

    if not m:

        return None

    url = m.group("url").rstrip(".,;:!?)\"'")

    # Evita capturar coisas como "pasta.txt" como url

    if "://" not in url and not url.lower().startswith("www."):

        # exige pelo menos um TLD com letra e ponto plausivel

        if not re.search(r"\.[a-z]{2,}(?:/|$)", url, re.IGNORECASE):

            return None

        # evita caminhos windows tipo C:\foo.bar

        if re.match(r"^[A-Za-z]:[\\/]", url):

            return None

    return url





def _extract_path(text: str) -> Optional[str]:

    m = _WIN_PATH_RE.search(text)

    if m:

        path = m.group("path").rstrip(" .;,:!?)\"'")

        return path

    return None





def _extract_common_folder(norm_ascii: str) -> Optional[str]:

    # procura nomes de pastas comuns no texto normalizado

    for key, value in _COMMON_FOLDERS.items():

        # match por palavra/frase

        if re.search(r"\b" + re.escape(key) + r"\b", norm_ascii):

            return value

    return None





def _clean_tail(text: str) -> str:

    return text.strip().strip("\"'").strip().rstrip(".!?")





def _looks_like_path(s: str) -> bool:

    if not s:

        return False

    return bool(re.match(r"^(?:[A-Za-z]:[\\/]|\\\\|~[\\/]|/)", s))




# ---------------------------------------------------------------------------

# Parsers por intent

# ---------------------------------------------------------------------------



def _parse_screenshot(norm: str, raw: str) -> Optional[dict[str, Any]]:

    patterns = [

        r"\b(tira|tirar|tire)\s+(um\s+)?(print|screenshot|captura)(\s+de\s+tela|\s+da\s+tela)?\b",

        r"\b(captura|capturar|capture)\s+(a\s+)?(tela|ecra|ecran|screen)\b",

        r"\b(screenshot|printscreen|print\s+screen)\b",

        r"\bprint\s+da\s+tela\b",

    ]

    for pat in patterns:

        if re.search(pat, norm):

            return {"intent": "screenshot", "args": {}, "confidence": 0.95, "raw": raw}

    return None





def _parse_screen_size(norm: str, raw: str) -> Optional[dict[str, Any]]:

    patterns = [

        r"\b(tamanho|resolucao|resolu[cç]ao)\s+(da|do)\s+(tela|ecra|ecran|screen|monitor)\b",

        r"\b(qual|me\s+diz|diga)\s+(o\s+)?(tamanho|resolucao|resolu[cç]ao)\s+(da|do)\s+(tela|ecra|screen)\b",

        r"\b(screen\s+size|tela\s+tamanho)\b",

    ]

    for pat in patterns:

        if re.search(pat, norm):

            return {"intent": "screen_size", "args": {}, "confidence": 0.95, "raw": raw}

    return None





def _parse_list_windows(norm: str, raw: str) -> Optional[dict[str, Any]]:

    patterns = [

        r"\b(lista|listar|mostra|mostrar|quais)\s+(as\s+)?(janelas|windows)(\s+abertas)?\b",

        r"\b(janelas|windows)\s+abertas\b",

        r"\blistar\s+janelas\b",

    ]

    for pat in patterns:

        if re.search(pat, norm):

            return {"intent": "list_windows", "args": {}, "confidence": 0.95, "raw": raw}

    return None





def _parse_active_window(norm: str, raw: str) -> Optional[dict[str, Any]]:

    patterns = [

        r"\b(janela|window)\s+(ativa|atual|em\s+foco|focada)\b",

        r"\b(qual|que)\s+(e\s+a\s+)?(janela|window)\s+(ativa|atual|em\s+foco)\b",

        r"\b(active\s+window|foreground\s+window)\b",

        r"\bmostra(r)?\s+(a\s+)?janela\s+(ativa|atual)\b",

    ]

    for pat in patterns:

        if re.search(pat, norm):

            return {"intent": "active_window", "args": {}, "confidence": 0.95, "raw": raw}

    return None





def _parse_mouse_move(norm: str, raw: str) -> Optional[dict[str, Any]]:

    # "mover mouse para 100 200" / "move o mouse pra 100,200" / "mouse para x=100 y=200"

    m = re.search(

        r"\b(mover?|mova|mexer?|mexe)\s+(o\s+)?(mouse|cursor|ponteiro)"

        r"(?:\s+(?:para|pra|ate|até|em|to))?\s*"

        r"(?:x\s*[=:]?\s*)?(?P<x>-?\d+)\s*(?:[,;x]\s*|(?:e\s+)|\s+)"

        r"(?:y\s*[=:]?\s*)?(?P<y>-?\d+)\b",

        norm,

    )

    if m:

        return {

            "intent": "mouse_move",

            "args": {"x": int(m.group("x")), "y": int(m.group("y"))},

            "confidence": 0.96,

            "raw": raw,

        }

    # variante "posiciona mouse 100 200"

    m = re.search(

        r"\b(posiciona|posicionar|coloca|colocar)\s+(o\s+)?(mouse|cursor|ponteiro)"

        r"(?:\s+(?:em|para|pra))?\s*"

        r"(?P<x>-?\d+)\s*(?:[,;x]\s*|\s+)(?P<y>-?\d+)\b",

        norm,

    )

    if m:

        return {

            "intent": "mouse_move",

            "args": {"x": int(m.group("x")), "y": int(m.group("y"))},

            "confidence": 0.95,

            "raw": raw,

        }

    return None





def _parse_mouse_click(norm: str, raw: str) -> Optional[dict[str, Any]]:

    # "clica" / "clique esquerdo" / "clique direito" / "duplo clique"

    if not re.search(r"\b(clica|clique|clicar|click|double\s*click|duplo\s*clique)\b", norm):

        return None



    button = "left"

    clicks = 1



    if re.search(r"\b(direito|right|botao\s+direito|bot[aã]o\s+direito)\b", norm):

        button = "right"

    elif re.search(r"\b(meio|middle|scroll|rodinha)\b", norm):

        button = "middle"

    elif re.search(r"\b(esquerdo|left|botao\s+esquerdo|bot[aã]o\s+esquerdo)\b", norm):

        button = "left"



    if re.search(r"\b(duplo|duas\s+vezes|double)\b", norm):

        clicks = 2



    # coordenadas opcionais: "clica em 100 200"

    x = y = None

    m = re.search(r"\b(?:em|para|pra|at|@)?\s*(?P<x>-?\d+)\s*(?:[,;x]\s*|\s+)(?P<y>-?\d+)\b", norm)

    if m:

        x, y = int(m.group("x")), int(m.group("y"))



    args: dict[str, Any] = {"button": button, "clicks": clicks}

    if x is not None and y is not None:

        args["x"] = x

        args["y"] = y



    confidence = 0.90

    if button != "left" or clicks != 1 or (x is not None):

        confidence = 0.96

    if norm.strip() in {"clica", "clique", "click"}:

        confidence = 0.93



    return {"intent": "mouse_click", "args": args, "confidence": confidence, "raw": raw}





def _parse_hotkey(norm: str, raw: str) -> Optional[dict[str, Any]]:

    # "atalho ctrl c" / "pressiona ctrl shift esc" / "teclas ctrl+alt+del"

    m = re.search(

        r"\b(atalho|hotkey|combo|teclas|tecla\s+de\s+atalho)\s+(?P<combo>.+)$",

        norm,

    )

    if not m:

        # "pressiona ctrl+c" (com + ou combo explícito)

        m = re.search(

            r"\b(pressiona|pressione|aperta|aperte|press)\s+(?P<combo>(?:[a-z0-9]+\s*[\+\s]\s*)+[a-z0-9]+)\s*$",

            norm,

        )

        if m:

            combo_raw = m.group("combo")

            # só aceita como hotkey se tiver modificador ou sinal de +

            if "+" not in combo_raw and not any(

                re.search(r"\b" + re.escape(k) + r"\b", combo_raw) for k in _MODIFIER_KEYS

            ):

                m = None

    if not m:

        return None



    combo_raw = m.group("combo").strip().rstrip(".!?")

    # separa por + ou espaço

    parts = [p.strip() for p in re.split(r"[\+\s]+", combo_raw) if p.strip()]

    if len(parts) < 2:

        return None



    keys: list[str] = []

    has_modifier = False

    for part in parts:

        p = _strip_accents(part.lower())

        if p in _MODIFIER_CANON:

            keys.append(_MODIFIER_CANON[p])

            has_modifier = True

        elif p in _KEY_ALIASES:

            keys.append(_KEY_ALIASES[p])

        elif re.fullmatch(r"[a-z0-9]", p) or re.fullmatch(r"f(?:[1-9]|1[0-2])", p):

            keys.append(p)

        else:

            # token desconhecido: tenta aceitar mas reduz confiança

            keys.append(p)



    if not keys:

        return None



    confidence = 0.95 if has_modifier else 0.75

    return {"intent": "hotkey", "args": {"keys": keys}, "confidence": confidence, "raw": raw}





def _parse_press_key(norm: str, raw: str) -> Optional[dict[str, Any]]:

    # "pressiona enter" / "aperta esc" / "tecla tab"

    m = re.search(

        r"\b(pressiona|pressione|aperta|aperte|tecla|aperte\s+a\s+tecla|pressione\s+a\s+tecla|press)\s+"

        r"(?P<key>[a-z0-9\u00c0-\u024f ]{1,30})$",

        norm,

    )

    if not m:

        return None



    key_raw = _collapse_ws(m.group("key").strip().rstrip(".!?"))

    key_norm = _strip_accents(key_raw.lower())



    # não roubar hotkeys com modificador

    parts = [p for p in re.split(r"[\+\s]+", key_norm) if p]

    if len(parts) > 1 and any(p in _MODIFIER_CANON for p in parts):

        return None



    # mapeia tecla

    if key_norm in _KEY_ALIASES:

        key = _KEY_ALIASES[key_norm]

    elif key_norm in _MODIFIER_CANON:

        key = _MODIFIER_CANON[key_norm]

    elif re.fullmatch(r"[a-z0-9]", key_norm) or re.fullmatch(r"f(?:[1-9]|1[0-2])", key_norm):

        key = key_norm

    else:

        # tenta última palavra (ex: "a tecla enter")

        last = key_norm.split()[-1] if key_norm.split() else ""

        if last in _KEY_ALIASES:

            key = _KEY_ALIASES[last]

        elif re.fullmatch(r"[a-z0-9]", last) or re.fullmatch(r"f(?:[1-9]|1[0-2])", last):

            key = last

        else:

            return None



    return {"intent": "press_key", "args": {"key": key}, "confidence": 0.94, "raw": raw}




def _parse_type_text(norm: str, raw: str) -> Optional[dict[str, Any]]:

    # "digita olá mundo" / "escreve ..."

    m = re.search(r"\b(digita|digitar|digite|escreve|escrever|escreva|type)\b\s+(?P<text>.+)$", norm, re.DOTALL)

    if not m:

        return None

    text = m.group("text")

    # preserva o texto original (com acentos/maiúsculas) removendo o prefixo do raw

    raw_match = re.search(r"\b(digita|digitar|digite|escreve|escrever|escreva|type)\b\s+", raw, re.IGNORECASE | re.DOTALL)

    if raw_match:

        text_out = raw[raw_match.end():].strip()

    else:

        text_out = text.strip()

    text_out = text_out.strip()

    if not text_out:

        return None

    # remove aspas envolventes se houver

    if len(text_out) >= 2 and ((text_out[0] == '"' and text_out[-1] == '"') or (text_out[0] == "'" and text_out[-1] == "'")):

        text_out = text_out[1:-1]

    return {"intent": "type_text", "args": {"text": text_out}, "confidence": 0.95, "raw": raw}





def _parse_open_url(norm: str, raw: str) -> Optional[dict[str, Any]]:

    # "abre o site youtube.com" / "abrir https://..." / "vai para google.com"

    has_open = bool(re.search(r"\b(abrir|abre|abra|vai\s+para|acessa|acesse|navega|navegue)\b", norm))

    has_site_word = bool(re.search(r"\b(site|pagina|p[aá]gina|url|link)\b", norm))

    url = _extract_url(raw) or _extract_url(norm)



    if url:

        if has_open or has_site_word:

            # normaliza URL sem esquema

            if not re.match(r"^https?://", url, re.IGNORECASE):

                url = "https://" + url

            return {"intent": "open_url", "args": {"url": url}, "confidence": 0.96, "raw": raw}

        # URL sozinha também é comando plausível

        if norm.strip() == _norm_ascii(url).strip() or norm.strip() == url.lower().strip():

            if not re.match(r"^https?://", url, re.IGNORECASE):

                url = "https://" + url

            return {"intent": "open_url", "args": {"url": url}, "confidence": 0.88, "raw": raw}



    # "abre o site youtube" (sem TLD explícito, mas intenção clara)

    if has_open and has_site_word:

        m = re.search(r"\b(?:site|pagina|p[aá]gina|url|link)\s+(?P<name>.+)$", norm, re.IGNORECASE)

        if m:

            name = _clean_tail(m.group("name"))

            if name:

                # se parece um domínio simples, monta https

                if "." in name or name in {"youtube", "google", "github", "gmail", "hotmail", "outlook"}:

                    url_guess = name

                    if "." not in url_guess:

                        url_guess = url_guess + ".com"

                    if not re.match(r"^https?://", url_guess, re.IGNORECASE):

                        url_guess = "https://" + url_guess

                    return {"intent": "open_url", "args": {"url": url_guess}, "confidence": 0.84, "raw": raw}



    return None





def _parse_open_folder(norm: str, raw: str) -> Optional[dict[str, Any]]:

    # "abre a pasta C:\Users" / "abrir pasta Downloads" / "abre o diretorio ..."

    if not re.search(r"\b(abrir|abre|abra|vai\s+para|acessa|acesse)\b", norm):

        return None

    if not re.search(r"\b(pasta|diretorio|diret[oó]rio|folder|dir)\b", norm):

        # também aceita "abre C:\..." direto

        path = _extract_path(raw)

        if path:

            return {"intent": "open_folder", "args": {"path": path}, "confidence": 0.93, "raw": raw}

        return None



    path = _extract_path(raw)

    if path:

        return {"intent": "open_folder", "args": {"path": path}, "confidence": 0.97, "raw": raw}



    # tenta pasta comum pelo nome

    norm_ascii = _norm_ascii(norm)

    common = _extract_common_folder(norm_ascii)

    if common:

        return {"intent": "open_folder", "args": {"path": common}, "confidence": 0.92, "raw": raw}



    # tenta extrair nome depois de "pasta/diretorio/folder"

    m = re.search(r"\b(?:pasta|diretorio|diret[oó]rio|folder|dir)\s+(?P<name>.+)$", norm)

    if m:

        name = _clean_tail(m.group("name"))

        # remove artigos iniciais

        name = re.sub(r"^(do|da|de|dos|das|o|a)\s+", "", name).strip()

        if name:

            # se sobrou algo tipo "downloads", já tratamos; aqui aceita literal

            return {"intent": "open_folder", "args": {"path": name}, "confidence": 0.72, "raw": raw}



    return None





def _parse_open_app(norm: str, raw: str) -> Optional[dict[str, Any]]:

    # "abre o notepad" / "abrir calculadora"

    if not re.search(r"\b(abrir|abre|abra|inicia|iniciar|inicie|executa|executar|rode|rodar|launch|start)\b", norm):

        return None

    # se claramente é site ou pasta, deixa os outros parsers pegarem

    if re.search(r"\b(site|pagina|p[aá]gina|url|link|pasta|diretorio|diret[oó]rio|folder)\b", norm):

        return None

    if _extract_url(raw):

        return None



    norm_ascii = _norm_ascii(norm)

    # remove verbo de abertura

    cleaned = re.sub(

        r"^(?:abrir|abre|abra|inicia|iniciar|inicie|executa|executar|rode|rodar|launch|start)\s+",

        "",

        norm_ascii,

    ).strip()

    cleaned = re.sub(r"^(?:o|a|os|as|app|aplicativo|programa)\s+", "", cleaned).strip()

    cleaned = _clean_tail(cleaned)

    if not cleaned:

        return None



    # match direto com apps conhecidos

    if cleaned in _COMMON_APPS:

        return {"intent": "open_app", "args": {"app": _COMMON_APPS[cleaned]}, "confidence": 0.96, "raw": raw}



    # match por alias contido (ex: "o bloco de notas")

    for alias, canon in sorted(_COMMON_APPS.items(), key=lambda kv: -len(kv[0])):

        if re.search(r"\b" + re.escape(alias) + r"\b", norm_ascii):

            return {"intent": "open_app", "args": {"app": canon}, "confidence": 0.94, "raw": raw}



    # se sobrou um nome simples (sem caminho/url), aceita como app genérico

    if len(cleaned) <= 60 and not _looks_like_path(cleaned):

        return {"intent": "open_app", "args": {"app": cleaned}, "confidence": 0.78, "raw": raw}



    return None





def _parse_list_dir(norm: str, raw: str) -> Optional[dict[str, Any]]:

    # "lista a pasta ..." / "o que tem na pasta ..." / "listar diretorio ..."

    has_list = bool(re.search(r"\b(lista|listar|liste|mostra|mostrar|mostre|exibe|exibir|ls|dir)\b", norm))

    has_what = bool(re.search(r"\b(o\s+que\s+tem|que\s+tem|conteudo|conte[uú]do|arquivos)\b", norm))

    has_folder_word = bool(re.search(r"\b(pasta|diretorio|diret[oó]rio|folder|dir)\b", norm))



    if not ((has_list and (has_folder_word or _extract_path(raw) or _extract_common_folder(_norm_ascii(norm)))) or (has_what and has_folder_word)):

        # "ls C:\..." / "dir C:\..."

        if has_list and _extract_path(raw):

            pass

        else:

            return None



    path = _extract_path(raw)

    if not path:

        path = _extract_common_folder(_norm_ascii(norm))

    if not path:

        # tenta extrair após palavra-chave

        m = re.search(r"\b(?:pasta|diretorio|diret[oó]rio|folder|dir|em|no|na)\s+(?P<name>.+)$", norm)

        if m:

            candidate = _clean_tail(m.group("name"))

            candidate = re.sub(r"^(do|da|de|dos|das|o|a)\s+", "", candidate).strip()

            if candidate and candidate not in {"a pasta", "o diretorio", "o diretorio"}:

                path = candidate



    if path:

        return {"intent": "list_dir", "args": {"path": path}, "confidence": 0.94, "raw": raw}



    # "listar pasta" sem caminho: ainda é list_dir mas sem path

    if has_list and has_folder_word:

        return {"intent": "list_dir", "args": {}, "confidence": 0.70, "raw": raw}



    return None




# ---------------------------------------------------------------------------

# API principal

# ---------------------------------------------------------------------------



_PARSERS = (

    # Mais específicos primeiro para evitar falsos positivos.

    _parse_screenshot,

    _parse_screen_size,

    _parse_list_windows,

    _parse_active_window,

    _parse_mouse_move,

    _parse_hotkey,

    _parse_press_key,

    _parse_mouse_click,

    _parse_type_text,

    _parse_open_url,

    _parse_open_folder,

    _parse_list_dir,

    _parse_open_app,

)





def parse_command(text: str) -> Optional[dict[str, Any]]:

    """

    Interpreta um comando em PT-BR para o controlador de PC do NEURA.



    Retorna:

        dict com {intent, args, confidence, raw} se for comando de PC.

        None se o texto nao parecer comando de PC.



    Nao executa nenhuma acao.

    """

    if not isinstance(text, str):

        return None



    raw = text.strip()

    if not raw:

        return None



    norm = _normalize(raw)

    if not norm:

        return None



    for parser in _PARSERS:

        result = parser(norm, raw)

        if result is not None:

            # garante shape consistente

            result.setdefault("args", {})

            result.setdefault("confidence", 0.0)

            result.setdefault("raw", raw)

            result.setdefault("intent", "unknown")

            # clamp confidence

            conf = result["confidence"]

            if not isinstance(conf, (int, float)):

                conf = 0.0

            result["confidence"] = float(max(0.0, min(1.0, conf)))

            return result



    return None





def help_text() -> str:

    """Retorna texto de ajuda com comandos suportados."""

    return "\n".join([

        "Comandos de PC suportados (NEURA):",

        "",

        "- Abrir pasta:",

        "  - abre a pasta C:\\Users",

        "  - abrir pasta Downloads",

        "",

        "- Abrir site/URL:",

        "  - abre o site youtube.com",

        "  - abrir https://exemplo.com",

        "",

        "- Abrir aplicativo:",

        "  - abre o notepad",

        "  - abrir calculadora",

        "",

        "- Listar pasta:",

        "  - lista a pasta C:\\Users",

        "  - o que tem na pasta Downloads",

        "",

        "- Mover mouse:",

        "  - mover mouse para 100 200",

        "",

        "- Clique do mouse:",

        "  - clica",

        "  - clique esquerdo / clique direito / duplo clique",

        "  - clica em 100 200",

        "",

        "- Digitar texto:",

        "  - digita ola mundo",

        "  - escreve \"bom dia\"",

        "",

        "- Pressionar tecla:",

        "  - pressiona enter",

        "  - aperta esc",

        "",

        "- Atalho de teclado:",

        "  - atalho ctrl c",

        "  - pressiona ctrl shift esc",

        "",

        "- Captura de tela:",

        "  - tira print",

        "  - captura a tela",

        "",

        "- Tamanho da tela:",

        "  - tamanho da tela",

        "  - resolucao do monitor",

        "",

        "- Janelas:",

        "  - listar janelas",

        "  - janela ativa",

    ])





__all__ = ["parse_command", "help_text"]


