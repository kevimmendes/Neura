# NEURA - Relatório de Desenvolvimento
## Dia 3 - 01/01/2027

### 1. Objetivo do dia
Dar à NEURA capacidade de interagir com o computador do utilizador de forma local e controlada: abrir pastas, ficheiros, aplicações e URLs; listar diretórios; controlar rato e teclado; obter informação do ecrã e capturas.

O foco do dia foi preparar a base técnica de automação local (módulos + roteador + controlador), com documentação e testes planeados, deixando a integração com o Brain/CLI/GUI como passo seguinte.

### 2. Trabalho realizado / planeado

#### 2.1. Implementado no código (nesta sessão)
Módulos de controlo do PC criados:

- **`core/system_actions.py`**: abrir pastas/ficheiros/URLs/aplicações; listar diretórios; criar pasta; obter/mudar diretório de trabalho; informação de ficheiro. Retorno padronizado `ok/action/message/data/error`.
- **`core/mouse_control.py`**: posição do rato, mover (suave), clique/duplo clique/clique direito, scroll e arrastar (Windows `ctypes`, `SendInput`).
- **`core/keyboard_control.py`**: escrever texto Unicode, pressionar teclas, atalhos, key down/up (Windows `SendInput`).
- **`core/screen_control.py`**: tamanho do ecrã, captura de ecrã, listar janelas e janela ativa (GDI/Win32; PIL opcional para screenshot).
- **`core/command_router.py`**: interpretar comandos em PT-BR e devolver intenção + argumentos (sem executar ações).
- **`core/pc_controller.py`**: fachada que liga router + módulos de sistema/rato/teclado/ecrã, com `safe_mode` e dispatch central.
- **`tests/test_pc_control.py`**: testes pytest (mocks; sem mexer no rato/teclado real, sem abrir apps reais).

Integração mínima aplicada nesta sessão:
- **`core/brain.py`**: `PCController` ligado no `process()` antes de intents/contexto/web. Quando o router reconhece comando de PC, o Brain devolve a resposta do comando e não dispara pesquisa web.

> Estado de verificação: módulos criados e compilados (`py_compile` OK). Smoke tests manuais seguros passaram (router, `screen_size`, `get_active_window`, `list_windows`, `get_cwd/list_dir/file_info`, dispatch do controller). A integração final no `main.py` e no `gui_server.py/gui` (feedback/contrato rico) fica pendente.

#### 2.2. Planeado / pendente integração
- **Integração com `main.py`:** suportar comandos de PC no loop de texto/voz com `speak_text` curto (sem ler listagens longas).
- **Integração com GUI (`gui_server.py` / `gui/app.js`):** mostrar tipo de ação/dados (`kind/action/data`) e preview de screenshot/listagens.
- **Confirmação/segurança:** confirmação para ações sensíveis; whitelist de apps; limites de paths quando necessário.
- **Comandos por voz:** usar a transcrição existente para disparar ações de PC com confirmação falada curta.
- **Macros:** sequências compostas (ex.: abrir app + escrever + clicar).

### 3. Ficheiros trabalhados/criados
- `core/system_actions.py`
- `core/mouse_control.py`
- `core/keyboard_control.py`
- `core/screen_control.py`
- `core/command_router.py`
- `core/pc_controller.py`
- `tests/test_pc_control.py`
- `core/brain.py` (integração mínima do router/controller)
- `DOCUMENTACAO/PLANO_DIA_03_PC_CONTROL.md`
- `DOCUMENTACAO/DIARIO_DE_DESENVOLVIMENTO/DIA_03.md` (este registo)

### 4. Comandos previstos (exemplos PT-BR)

| Intenção | Exemplo de comando (PT-BR) | Ação prevista |
|---|---|---|
| Abrir pasta | "Abre a pasta C:\Users\SnyX\Documents" | Abrir diretório no Explorador |
| Abrir URL | "Abre o site https://youtube.com" | Abrir URL no navegador |
| Abrir aplicação | "Abre o notepad" | Iniciar aplicação permitida |
| Listar diretório | "Lista a pasta C:\Users\SnyX\Documents" | Listar conteúdo do diretório |
| Mover rato | "Move o mouse para 1200 600" | Posicionar cursor |
| Clicar | "Clica" / "Clique direito" / "Duplo clique" | Executar clique |
| Arrastar | "Arrasta para 400 500" | Arrastar cursor |
| Scroll | "Scroll para baixo" | Rolar roda do rato |
| Escrever texto | "Escreve olá mundo" | Digitar no campo ativo |
| Atalho de teclado | "Atalho ctrl c" | Executar combinação de teclas |
| Capturar ecrã | "Tira print" | Guardar captura de ecrã |
| Tamanho do ecrã | "Tamanho da tela" | Obter resolução |
| Janelas abertas | "Listar janelas" | Listar janelas visíveis |
| Janela ativa | "Janela ativa" | Mostrar janela em primeiro plano |

### 5. Segurança e limites
- **Máquina do dono:** automação local destinada à máquina do próprio utilizador.
- **Safe mode por omissão:** bloquear apps fora da whitelist; validar parâmetros; sem shell desnecessária.
- **Sem ações destrutivas por padrão:** não implementar apagar/formatar/encerrar sistema/alterações perigosas.
- **Confirmação para ações sensíveis:** previsto para operações com impacto (ficheiros, apps, macros).
- **Risco real:** mover/clicar/digitar mexe no estado real do PC; comandos errados podem clicar/fechar algo indesejado. Testes devem usar mocks, não ações reais.

### 6. Testes
- **Testes automatizados:** `tests/test_pc_control.py` criado (pytest, `tmp_path` + mocks; sem mover rato real, sem clicar real, sem abrir apps reais).
- **Execução:** `python -m py_compile` OK nos módulos/teste. `pytest` não está instalado no ambiente atual; execução da suíte pendente.
- **Smoke manual (seguro):** imports e funções read-only (`get_cwd`, `list_dir`, `file_info`, `screen_size`, `get_active_window`, `list_windows`, parse/dispatch de comandos) OK.

### 7. Próxima etapa
1. Expor comandos no `main.py` com resposta falada curta (`speak_text`) para não ler listagens longas.
2. Expor `action/data/kind` no `gui_server.py`/GUI com feedback visual.
3. Integrar voz (PTT/transcrição) aos comandos de PC.
4. Implementar confirmação/whitelist e limites por ação.
5. Criar macros seguras.
6. Executar testes `tests/test_pc_control.py` e registar resultados reais.

### 8. Estado do projeto
**Dia 3: Em processo (base funcional criada).**

A base modular de controlo local do PC foi criada (sistema, rato, teclado, ecrã, router e controller), validada com compilação/smoke tests seguros e ligada ao `Brain` para comandos explícitos. Falta polir a integração com CLI/GUI e executar a suíte pytest.
