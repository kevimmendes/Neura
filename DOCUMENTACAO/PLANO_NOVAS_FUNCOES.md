# NEURA - Plano de Novas Fun??es

**Data:** 31/12/2026  
**Estado:** planeado/organizado (sem implementa??o completa no c?digo nesta etapa)  
**Origem:** consolida??o de 10 subagentes (explore/general) + leitura do c?digo atual.

## 1. Contexto real observado

- Pipeline atual: `main.py` -> `Brain.process()` -> corre??es (`Learning`) -> inten??o (`Intent`) -> contexto (`ConversationContext`) -> an?lise (`Language`/`Semantics`) -> conhecimento (`Knowledge`) -> web (`WebSearch`) -> resposta (`AnswerGenerator`) -> mem?ria (`Memory`).
- Persist?ncia: SQLite `data/neura_memory.db` (`memories`, `interactions`, `corrections`, `knowledge`, `learning_*`).
- Interfaces: CLI texto + voz push-to-talk (Vosk/pyttsx3).
- Lacunas principais: sem comandos de ensino no chat, avaliador sem 4 crit?rios completos, storage duplicado/sem scoring robusto, testes manuais/sujos, config/logging fr?geis, redes neurais fora do pipeline.

## 2. Backlog priorizado

### P0 - Base de uso di?rio (fazer primeiro)

| Fun??o | Valor | M?dulos afetados | Complexidade | Depend?ncias |
|---|---|---|---:|---|
| Roteador de comandos (`/ajuda`, `/...`) | Ponto ?nico para novas fun??es sem quebrar conversa | `main.py`, `core/brain.py`, novo `core/commands.py` | S | Nenhuma |
| Comandos de ensino/corre??o (`/corrigir`, `/ensinar`, `/lembrar`, `/esquecer`) | Fecha ciclo erro -> corre??o -> aprendizagem | `core/commands.py`, `core/brain.py`, `core/learning.py`, `core/memory.py` | S | Roteador |
| Perfil do usu?rio local (nome, tom, objetivos, privacidade) | Personaliza??o e defaults consistentes | novo `core/profile.py`, `core/memory.py`, `core/brain.py`, `core/answer_generator.py` | S | Roteador/schema simples |
| Modo foco/offline (`/modo offline|online|foco`) | Evita web quando n?o precisa; reduz ru?do/lat?ncia | `core/brain.py`, `core/web_search.py`, `config.py` | S | Config |
| Estat?sticas locais (`/stats`) | Visibilidade do que a NEURA aprendeu | `core/learning.py`, `core/memory.py`, `core/knowledge.py`, `core/commands.py` | S | Roteador |
| Cache web local com TTL | Menos chamadas repetidas; melhor resposta offline | `core/web_search.py`, `core/memory.py`/novo cache | M | Modo offline |

### P1 - Utilidade recorrente

| Fun??o | Valor | M?dulos afetados | Complexidade | Depend?ncias |
|---|---|---|---:|---|
| Explica??o de fontes/origem (`/porque`) | Confian?a: corre??o, mem?ria, knowledge, web, cache | `core/brain.py`, `core/answer_generator.py`, `core/web_search.py`, `main.py` | S-M | Contrato de resposta |
| Resumo de conversa (`/resumo`) | Recupera??o r?pida de contexto | `core/conversation_context.py`, `core/memory.py`, novo `core/summarizer.py` | M | Hist?rico persistido |
| Exportar mem?ria/conhecimento (`/exportar json|md`) | Backup e auditoria local | novo `core/exporter.py`, `core/memory.py`, `core/learning.py`, `core/knowledge.py` | S | Config caminho |
| Agenda/lembretes locais (`/lembrar ...`, `/agenda`, `/feito`) | Utilidade pessoal concreta | novo `core/reminders.py`, `main.py`, `core/voice.py` | M | Roteador + poll no loop |
| ?ndice local FTS5 | Busca local por palavras em knowledge/corre??es/intera??es | `core/knowledge.py`, `core/memory.py`, novo `core/local_index.py` | M | Migra??o SQLite FTS5 |

### P2 - Expans?o controlada

| Fun??o | Valor | M?dulos afetados | Complexidade | Depend?ncias |
|---|---|---|---:|---|
| Importa??o de documentos locais (`/importar`) | Alimentar NEURA com notas/docs sem internet | novo `core/documents.py`, `core/local_index.py`, `core/commands.py` | M-L | FTS5; parser PDF opcional |
| Modo estudo/quiz (`/estudar`, `/quiz`, `/responder`) | Pr?tica ativa sobre conhecimento guardado | novo `core/study.py`, `core/evaluator.py`, `core/learning.py` | M | ?ndice + ensino + stats |

## 3. Avaliador 4 crit?rios (DIA 2 -> DIA 3)

Objetivo do di?rio: relev?ncia, completude, correspond?ncia sem?ntica, consist?ncia.

### API alvo (planeada)

- `evaluate_relevance(question, answer, expected_concepts/question_type) -> dict`
- `evaluate_completeness(answer, expected_concepts, required_concepts=None) -> dict`
- `evaluate_semantic_match(question, answer, expected_answer=None, expected_concepts=None) -> dict`
- `evaluate_consistency(answer, sources=None, reference_facts=None) -> dict`
- `evaluate(question, answer, expected_concepts, ..., weights=None) -> dict` (agrega os 4)

### Resultado alvo

```text
{
  "score": 0-100,
  "success": bool,
  "criteria": {
    "relevance": {"score": ..., ...},
    "completeness": {"score": ..., "matched": [...], "missing": [...]},
    "semantic_match": {"score": ..., ...},
    "consistency": {"score": ..., "status": "consistent|inconsistent|unknown", ...}
  },
  "weights": {...}
}
```

### Compatibilidade

- Manter `evaluate_answer()` como wrapper de compatibilidade.
- Persistir detalhe por crit?rio no hist?rico de avalia??es (`Learning.record_evaluation`/esquema a evoluir).

## 4. Comandos de ensino (desenho)

| Comando | Sintaxe | Comportamento |
|---|---|---|
| `/corrigir` | `/corrigir <resposta correta>` | Corrige a ?ltima resposta (usa ?ltima intera??o do contexto) |
| `/ensinar` | `/ensinar <pergunta> => <resposta>` | Registra par expl?cito pergunta/resposta |
| `/lembrar` | `/lembrar <categoria>: <conte?do>` | Guarda mem?ria categorizada |
| `/esquecer` | `/esquecer <id>` | Remove mem?ria por id (a implementar) |
| `/debug` | `/debug on|off` | Liga/desliga diagn?sticos |
| `/ajuda` | `/ajuda` | Lista comandos |

Regras:
- Comandos s?o tratados antes do pipeline normal e n?o viram contexto de conversa.
- Respostas de comando curtas e seguras para voz.
- Sem `print` em camada de dados; confirma??o no chamador.

## 5. Corre??es t?cnicas de base (P0 t?cnico)

1. Remover side-effects de import em `core/neural_network.py` e `core/neural_network_v2.py` (`main()` + `if __name__ == "__main__"`).
2. Isolar testes da DB real (`tmp_path` + inje??o de `database_path` em `Memory/Knowledge`).
3. Unificar DB/config/logging (`core/database.py`, `config.py`, `logging`).
4. Reescrever `Knowledge.search()` com normaliza??o + scoring (cobertura/precis?o/especificidade).
5. Definir contrato de resposta do `Brain` (texto, fala, fontes, tipo, confian?a).

## 6. Ordem de execu??o recomendada

1. P0 t?cnico (side-effects, testes isolados, config/logging).
2. Storage ?nico + `Knowledge.search()` com scoring.
3. Contrato de resposta do `Brain`.
4. Comandos `/corrigir`, `/ensinar`, `/lembrar`, `/debug`, `/ajuda`.
5. Avaliador 4 crit?rios + testes automatizados.
6. Cache/offline/fontes/resumo/exporta??o.

## 7. Detalhe t?cnico consolidado (subagentes)

### 7.1 Contrato de resposta do Brain
- `process()` mant?m compatibilidade (str), mas adicionar `process_message(...) -> BrainResponse`.
- `BrainResponse`: `text`, `route` (`command|correction|intent|follow_up|knowledge|web|fallback|error`), `ok`, `sources`, `confidence`, `question_original`, `question_contextualized`, `topic`, `intent`, `debug`, `error`.
- `main.py` passa a usar `text` (limpo) e `speak_text`; remove parsing por regex de `Fontes:`.

### 7.2 Comandos de ensino/opera??o (especifica??o)
- Tratar comando no topo de `Brain.process()` (antes de corre??o/intent/contexto); comando n?o chama `save_response()` nem altera t?pico.
- Sintaxe:
  - `/corrigir <resposta correta>` -> corrige a ?ltima pergunta (`context.get_last_interaction()`).
  - `/ensinar <pergunta> => <resposta>` (aceitar `=>`, `->`, `|`, ` = `, ` : `).
  - `/lembrar <categoria>: <conte?do>`.
  - `/esquecer <id>`.
  - `/debug on|off|status`.
  - `/ajuda`.
- Respostas de comando: 1 linha, sem markdown/URLs longas, seguras para voz.
- Mudan?as m?nimas: `Memory.save_memory()` retorna id; `Memory.delete_memory/get_memory/list_memories()`; `Learning.save_correction()` faz upsert e deixa de imprimir; `Brain.debug` + `_dbg()`.

### 7.3 Knowledge.search() com scoring
- Assinatura alvo: `search(words, *, core_words=None, min_score=0.45, min_coverage=1.0, min_precision=0.0, limit=1)`.
- Normalizar keywords na escrita e leitura (lower, sem acento, tokens limpos, dedupe).
- Score: cobertura IDF (0.60) + precis?o sobre `core_words` (0.20) + especificidade (0.20); rejeitar cobertura insuficiente.
- Default `min_coverage=1.0` evita sequestro por registro gen?rico (`capital` n?o casa `capital,franca` sozinho).
- Retorno compat?vel: objeto com `id/question/answer/keywords/score/...` e acesso legado `result[2]` / unpack.

### 7.4 Base t?cnica (storage/config/logging)
- `Memory/Knowledge` aceitam `database_path|conn`; `Brain` cria 1 conex?o compartilhada.
- `core/database.py`: WAL, `foreign_keys=ON`, `busy_timeout`, migrations por `user_version`.
- `config.py`: paths, DB, voz, web timeout, `LOG_LEVEL`, flags de debug.
- `logging` por m?dulo; sem `print` em persist?ncia.

### 7.5 Falhas concretas mapeadas
- Follow-up captura pergunta nova por prefixo e contamina t?pico.
- Testes `test_memory/test_learning/test_knowledge/test_brain` sujam DB real ou s?o interativos.
- `neural_network*.py` treinam no import.
- `corrections` tem DDL duplicado; 3 conex?es por `Brain`; `learning_*` ausentes no DB observado.

## 8. Crit?rio de pronto (quando implementar)

- `pytest -q` passa sem tocar `data/neura_memory.db`.
- Importar m?dulos n?o executa treino nem escreve stdout inesperado.
- Comandos de ensino funcionam por texto e n?o quebram voz.
- Avaliador reporta 4 crit?rios com teste cobrindo caso irrelevante, incompleto, semanticamente equivalente e inconsistente.
- Nenhum commit/push autom?tico (commits manuais do dono do projeto).
