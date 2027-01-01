# NEURA - Plano Dia 3: Controlo do PC (rato/teclado/ecrã)

**Data alvo:** 01/01/2027 (planeamento)  
**Estado:** planeado (sem implementação destrutiva)  
**Dependências:** Dia 2 (base do Brain/CLI/GUI estável), P0 técnico recomendado (CommandRouter, contrato de resposta, config/logging).

## 1. Objetivo

Dar à NEURA capacidade local de controlar o PC por comandos em PT-BR (rato, teclado, ecrã e ações de sistema seguras), com validação, auditoria e retorno padronizado. O foco é utilidade diária (automação simples) sem comprometer segurança.

## 2. Arquitetura

Fluxo principal:

`Entrada (CLI/GUI)` -> `Brain.process()` -> `CommandRouter` -> `PCController` -> `system_actions | mouse_control | keyboard_control | screen_control` -> `dict padrão` -> resposta formatada/log.

| Camada | Ficheiro previsto | Responsabilidade |
|---|---|---|
| Router | `core/command_router.py` | Detectar comando de PC, normalizar PT-BR, extrair argumentos, rejeitar ambiguidades perigosas. |
| Orquestrador | `core/pc_controller.py` | Aplicar política (`safe_mode`, whitelist, rate limit), despachar ação, medir tempo, devolver contrato padrão. |
| Sistema | `core/system_actions.py` | Ações seguras: abrir app/URL permitido, info de sistema, listar janelas/processos (read-only). Sem delete/format/shutdown. |
| Rato | `core/mouse_control.py` | Mover, clicar, duplo clique, scroll, obter posição. Coordenadas absolutas (origem topo-esquerda). |
| Teclado | `core/keyboard_control.py` | Escrever texto, pressionar tecla, hotkeys (ctrl+c/v/alt+tab). |
| Ecrã | `core/screen_control.py` | Tamanho do ecrã, captura de ecrã para raiz permitida, cor/pixel opcional (read-only). |

Notas de desenho:
- `PCController` não recebe texto livre cru para execução shell; recebe ação tipada + args validados.
- Cada módulo devolve dados simples; o `PCController` normaliza o dict final.
- Configuração em `config.py`: `PC_SAFE_MODE`, `PC_ALLOWED_APPS`, `PC_ALLOWED_ROOTS`, `PC_ACTION_RATE_LIMIT_MS`, `PC_CONFIRM_DANGEROUS`.

## 3. Tabela de intents/comandos PT-BR e exemplos

| Intent | Comandos PT-BR (exemplos) | Ação interna | Exemplo de uso |
|---|---|---|---|
| `pc.mouse.position` | `posição do rato`, `onde está o rato` | `mouse_control.get_position()` | `posição do rato` |
| `pc.mouse.move` | `move rato para X Y`, `mover cursor para 500 300` | `mouse_control.move(x,y)` | `move rato para 1200 400` |
| `pc.mouse.click` | `clica`, `clique esquerdo`, `clique direito em 500 300` | `mouse_control.click(button,x?,y?)` | `clique direito` |
| `pc.mouse.double_click` | `duplo clique`, `double click` | `mouse_control.double_click(x?,y?)` | `duplo clique em 800 500` |
| `pc.mouse.scroll` | `rola para cima/baixo N`, `scroll -3` | `mouse_control.scroll(amount)` | `rola para baixo 5` |
| `pc.keyboard.type` | `escreve <texto>`, `digita olá mundo` | `keyboard_control.type_text(text)` | `escreve bom dia` |
| `pc.keyboard.press` | `pressiona enter`, `carrega em esc` | `keyboard_control.press(key)` | `pressiona enter` |
| `pc.keyboard.hotkey` | `atalho ctrl c`, `pressiona ctrl shift s` | `keyboard_control.hotkey(keys)` | `atalho ctrl v` |
| `pc.screen.size` | `tamanho do ecrã`, `resolução do ecrã` | `screen_control.get_size()` | `tamanho do ecrã` |
| `pc.screen.screenshot` | `tira captura de ecrã`, `screenshot` | `screen_control.screenshot(path?)` | `tira captura de ecrã` |
| `pc.system.open_app` | `abre notepad`, `abrir calculadora` | `system_actions.open_app(name)` | `abre notepad` |
| `pc.system.open_url` | `abre https://...`, `abrir site ...` | `system_actions.open_url(url)` | `abre https://example.com` |
| `pc.system.info` | `info do sistema`, `que janelas estão abertas` | `system_actions.system_info()/list_windows()` | `que janelas estão abertas` |

Regras de parsing:
- Números de coordenadas/scroll validados (inteiros, limites do ecrã).
- Texto para `type` preserva espaços; comprimento máximo configurável.
- Comando desconhecido/ambíguo: `ok=false`, sem execução.

## 4. Contrato de retorno (dict padrão)

Todos os métodos de `PCController`/módulos retornam:

```python
{
    "ok": True,                       # bool: sucesso da ação
    "action": "pc.mouse.move",        # string: intent/ação executada
    "data": {"x": 500, "y": 300},     # dict: resultado (ou {})
    "error": None,                    # None | string curta (código/mensagem)
    "requires_confirmation": False,   # bool: true quando ação sensível bloqueada
    "meta": {
        "ts": "2027-01-01T00:00:00Z",
        "elapsed_ms": 12,
        "safe_mode": True,
        "source": "brain"             # cli/gui/test
    }
}
```

Erros previstos (exemplos): `invalid_args`, `out_of_bounds`, `not_whitelisted`, `path_not_allowed`, `rate_limited`, `unsupported_platform`, `dependency_missing`, `not_implemented`.

## 5. Integração prevista (Brain + GUI)

### Brain (`core/brain.py`)
- Em `process()`, detetar comando de PC **antes** do pipeline web/knowledge (logo após normalização/roteador de comandos).
- Ordem sugerida: correções/aprendizado explícito -> comandos (`/ajuda`, `/stats`, etc.) -> **comando PC** -> intents conversacionais -> contexto/knowledge/web.
- Se for comando PC: chamar `CommandRouter/PCController`, formatar resposta curta para voz/texto e devolver sem pesquisa web.
- Registar ação no log (e opcionalmente em memória de auditoria) sem gravar segredos/dados sensíveis desnecessários.

### GUI (`gui_server.py`)
- Opção A (preferida): reutilizar `POST /api/chat` (o Brain já roteia); resposta inclui texto da execução.
- Opção B (debug/controlo direto): adicionar `POST /api/pc` com body `{"command":"..."}` retornando o dict padrão.
- GUI mostra confirmação visual quando `requires_confirmation=true` ou `ok=false`.
- Não expor ações destrutivas na UI.

## 6. Segurança

- **safe_mode=True por defeito:** bloqueia ações fora da whitelist e qualquer ação destrutiva.
- **Whitelist de apps:** apenas nomes/caminhos aprovados em config (ex.: `notepad`, `calc`). Sem argumentos shell arbitrários.
- **Whitelist de URLs:** apenas `http/https`; bloquear `file:`, `javascript:`, executáveis remotos.
- **Roots permitidos:** screenshots/ficheiros só em raízes aprovadas (ex.: `C:\Users\SnyX\Documents\NEURA\data\`); validar caminho real (`resolve`) contra roots.
- **Confirmação para delete/format/shutdown:** não implementar destrutivos. Se pedido, devolver `ok=false`, `requires_confirmation=true` (ou `not_implemented`) com mensagem segura.
- **Rate limit de ações:** intervalo mínimo (ex.: 100 ms) e máximo por minuto por sessão para evitar loops/click spam.
- **Sem shell injection:** usar APIs (`ctypes`/`subprocess` com lista fixa) e nunca `shell=True` com input do utilizador.
- **Auditoria:** log local de ação, args normalizados, resultado e erro.

## 7. Requisitos

- Windows 10/11 (APIs Win32).
- Python stdlib: `ctypes`, `ctypes.wintypes`, `time`, `subprocess`, `os`, `pathlib`, `json`, `re`, `datetime`.
- `ctypes` (user32/kernel32) para rato/teclado/medições de ecrã (`SendInput`, `SetCursorPos`, `GetSystemMetrics`, etc.).
- **Pillow opcional** para screenshot (`ImageGrab.grab`). Se ausente: `screen.screenshot` devolve `dependency_missing` com instrução clara; restantes ações continuam.
- Sem dependências pesadas novas para o MVP.

## 8. Checklist de implementação

- [x] Criar `core/pc_controller.py` com contrato de retorno e política de segurança.
- [ ] Criar `core/mouse_control.py` (move/click/double/scroll/position).
- [ ] Criar `core/keyboard_control.py` (type/press/hotkey com mapa PT-BR/EN).
- [ ] Criar `core/screen_control.py` (size/screenshot opcional).
- [ ] Criar `core/system_actions.py` (open_app/open_url/info) com whitelist.
- [ ] Adicionar deteção/roteamento de comandos PC no `CommandRouter`.
- [ ] Integrar no `Brain.process()` antes do pipeline web/knowledge. (pendente)
- [ ] (Opcional) Expor `POST /api/pc` no `gui_server.py`; manter `/api/chat` funcional.
- [ ] Adicionar config/flags em `config.py` (safe_mode, whitelist, roots, rate limit).
- [ ] Testes unitários com mocks de `ctypes/subprocess` (sem mover rato real nos testes).
- [ ] Teste de integração: comando PC não dispara web search.
- [ ] Atualizar docs (`README`/diário Dia 3) com exemplos e limites.

## 9. Riscos reais

- **Controlo do rato/teclado pode atrapalhar o utilizador:** um `move/click/type` no momento errado interfere com trabalho ativo. Mitigar com `safe_mode`, rate limit e comandos explícitos.
- **Ações irreversíveis:** delete/format/shutdown são perigosas. Mitigar não implementando destrutivos e exigindo confirmação/bloqueio.
- **Caminhos inválidos ou fora da raiz:** screenshots/abertura de ficheiros podem apontar para locais indevidos. Mitigar com validação de path e roots permitidos.
- **Foco de janela errado:** texto/atalho pode ir para a app errada. Mitigar com confirmação de janela ativa (quando possível) e respostas claras.
- **Dependência de plataforma:** APIs Win32 não funcionam fora do Windows. Mitigar com `unsupported_platform` limpo.
- **Automação em loop:** comandos repetidos podem causar spam de input. Mitigar com rate limit e logs.
