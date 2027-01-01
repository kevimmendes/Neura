# NEURA - Relatório de Desenvolvimento
## Dia 2 - 30/12/2026

### 1. Objetivo do dia
Continuar o desenvolvimento da inteligência da NEURA, melhorando a capacidade de reconhecer conceitos, relacionar palavras e avaliar as respostas produzidas.

### 2. Trabalho realizado

**2.1. Desenvolvimento da semântica**
- Expansão do dicionário de sinónimos.
- Adição de relações entre palavras como "reconhecer" e "identificar".
- Adição de relações entre "padrão", "modelo" e "regularidade".
- Melhoria da expansão de conceitos através do módulo `Semantics`.

**2.2. Desenvolvimento do avaliador**
- Integração do módulo `Semantics` no `Evaluator`.
- Implementação de comparação semântica.
- Melhoria da identificação de conceitos encontrados e em falta.
- Manutenção do registo de avaliações na base de dados através do módulo `Learning`.

### 3. Ficheiros trabalhados

- `core/semantics.py`
- `core/evaluator.py`
- `tests/test_evaluator.py`

### 4. Testes realizados

| Teste | Resultado |
|---|---|
| Correspondência direta | 100% |
| Correspondência semântica | 100% |
| Identificação de conceitos em falta | 66,67% |
| Registo de avaliação | Aprovado |
| Estatísticas de aprendizagem | Aprovado |

### 5. Resultados alcançados

A NEURA já consegue:
- Reconhecer conceitos através de correspondência directa.
- Identificar algumas expressões semanticamente equivalentes.
- Detectar conceitos que faltam numa resposta.
- Calcular uma pontuação de avaliação.
- Guardar os resultados na base de dados.

### 6. Limitações atuais

O avaliador ainda depende de regras e relações lexicais. Não compreende completamente o significado das frases e ainda não consegue verificar de forma geral se uma resposta está cientificamente correcta.

### 7. Próxima etapa

Desenvolver um sistema de avaliação mais completo, com quatro critérios:

1. Relevância da resposta.
2. Completude dos conceitos.
3. Correspondência semântica.
4. Consistência da informação.

O objetivo será tornar a avaliação da NEURA mais rigorosa e permitir acompanhar a sua evolução através de testes.

### 8. Estado do projeto

**Dia 2: Em processo.**

Os testes de correspondência directa e semântica foram aprovados.

**Próxima sessão:** continuar o desenvolvimento do avaliador inteligente, mantendo a arquitetura sem dependência de APIs externas de modelos de linguagem.

## 9. Continuação - 31/12/2026

### 9.1. O que faltava

No fecho da primeira parte do Dia 2, a NEURA já tinha uma base funcional de avaliação semântica, mas ainda faltavam pontos importantes para cumprir a próxima etapa definida no diário:

- O avaliador media principalmente a cobertura de conceitos esperados (correspondência directa/semântica), sem separar a avaliação nos quatro critérios previstos.
- Não existia ainda uma estrutura explícita para calcular e registar **relevância**, **completude**, **correspondência semântica** e **consistência** como métricas independentes.
- Faltava definir com clareza como os comandos de ensino/correção entram no ciclo de avaliação e aprendizagem (correção -> exemplo reutilizável -> nova avaliação).
- Era necessário consolidar a base técnica para evoluir o avaliador sem perder o histórico já guardado em `learning_evaluations` e sem quebrar os testes existentes.
- Faltava transformar os problemas conhecidos (efeitos colaterais no import, testes a tocar na base real, `Knowledge.search()` frágil, `config.py` vazio, `print()` espalhado, esquema duplicado) num plano de implementação ordenado.

### 9.2. Trabalho realizado nesta continuação

#### Análise técnica do estado atual

- **Pipeline Brain:** `process()` devolve `str`; sem roteador de comandos; o tratamento de seguimento por prefixo pode contaminar o tópico; parte da análise (`question_type`, `grouped_words`, intenção) é descartada; há `print()` de depuração no núcleo.
- **Armazenamento:** `Memory/Knowledge/Learning` abrem 3 ligações ao mesmo `data/neura_memory.db`; a tabela `corrections` tem DDL duplicado; `Memory/Knowledge` não aceitam injeção de `database_path`; `Learning.save_correction()` faz `print()`.
- **NLP/Avaliador:** o `Evaluator` mede cobertura de conceitos, mas não recebe `question`/fontes/factos para os 4 critérios; `Semantics`/`Morphology` têm léxico pequeno; `Language`/`AnswerGenerator` duplicam lógica de foco/normalização.
- **Voz/Web/Testes:** `core/neural_network.py` e `core/neural_network_v2.py` treinam no import (efeito colateral pesado); `test_memory.py`, `test_learning.py` e `test_knowledge.py` usam a base real; `test_brain.py` e `test_knowledge.py` são scripts interativos.

#### Planeamento das 4 métricas do avaliador (Dia 2 -> Dia 3)

1. **Relevância da resposta:** verificar se a resposta aborda o que foi perguntado.
2. **Completude dos conceitos:** medir a cobertura dos conceitos esperados.
3. **Correspondência semântica:** medir equivalência de significado, não só igualdade literal.
4. **Consistência da informação:** verificar alinhamento com factos esperados/fontes e ausência de contradições.

API alvo planeada:
- `score_relevance(...)`, `score_completeness(...)`, `score_semantic_match(...)`, `score_consistency(...)`
- `evaluate(...)` agregado com pesos e detalhes por critério
- `evaluate_answer(...)` mantido como compatibilidade

Estado: **planeado e estruturado**; implementação por critério preparada para integração incremental no código.

#### Comandos de ensino (fluxo organizado)

- Comandos planeados: `/corrigir <resposta correta>`, `/ensinar <pergunta> => <resposta>`, `/lembrar <categoria>: <conteúdo>`, `/esquecer <id>`, `/debug on|off|status`, `/ajuda`.
- Os comandos devem ser tratados no topo de `Brain.process()` (antes de correções/intenção/contexto) e não devem gravar interação/contexto normal nem alterar o tópico.
- Respostas de comando: curtas, numa linha, seguras para voz.
- Base existente: `Learning.save_correction/get_corrections/save_example/resolve_error`, `Memory.save_memory/get_memories`.
- Ajustes mínimos planeados: `Memory.save_memory()` devolver id; `Memory.delete_memory/get_memory/list_memories()`; `Learning.save_correction()` fazer upsert e deixar de imprimir.

Estado: **base existente no código e fluxo organizado**; comandos de chat planeados para implementação no `main.py`/`Brain`.

#### Correções técnicas prioritárias (P0)

- Remover efeitos colaterais de import em `core/neural_network.py` e `core/neural_network_v2.py` (`main()` + `if __name__ == "__main__"`).
- Isolar testes da base real (`data/neura_memory.db`) usando base temporária (`tmp_path`) e padronizar execução com `pytest`.
- Unificar acesso SQLite (`core/database.py`, uma ligação, WAL, `busy_timeout`, `foreign_keys=ON`, migrações por `user_version`) e eliminar duplicação de tabelas.
- Reescrever `Knowledge.search()` com normalização e pontuação (cobertura, precisão, especificidade), evitando correspondências genéricas.
- Introduzir `config.py` real e logging (`logging`) em vez de `print()` espalhado.
- Definir contrato de resposta do `Brain` (`text`, `speak_text`, `sources`, `route`, `confidence`, `debug/error`) para remover parsing frágil no `main.py`.

Estado: **planeado/priorizado**; implementação técnica pendente.

#### Novas funções organizadas (backlog)

Documento criado: `DOCUMENTACAO/PLANO_NOVAS_FUNCOES.md`.

- **P0:** roteador de comandos, ensino/correção, perfil local, modo offline/foco, `/stats`, cache web com TTL.
- **P1:** explicação de fontes/origem (`/porque`), resumo de conversa, exportação JSON/MD, lembretes/agenda local, índice local FTS5.
- **P2:** importação de documentos locais, modo estudo/quiz.

### 9.3. Validação

- Testes automatizados novos: **não executados** nesta continuação.
- Teste existente de referência: `tests/test_evaluator.py` cobre correspondência directa, correspondência semântica, conceitos em falta, registo de avaliação e estatísticas.
- Resultado desta continuação: **planeamento técnico e documentação organizados**; validação prática das 4 métricas e das correções P0 fica pendente de implementação e execução.

### 9.4. Próximos passos (Dia 3)

1. Implementar no `Evaluator` o cálculo separado das 4 métricas (relevância, completude, correspondência semântica, consistência).
2. Adaptar `evaluate_answer()` para devolver pontuação por critério e pontuação final agregada, mantendo compatibilidade com o formato atual.
3. Melhorar o detalhe gravado em `learning_evaluations` (incluir métricas individuais e resumo do caso avaliado).
4. Criar/atualizar testes automatizados para cobrir cada critério e cenários de falha.
5. Implementar base técnica P0: efeitos colaterais de import, testes isolados com base temporária, `config.py` e logging mínimo.
6. Implementar comandos de ensino no chat (`/corrigir`, `/ensinar`, `/lembrar`, `/debug`, `/ajuda`).
7. Executar os testes e registar resultados reais no diário do Dia 3.

### 9.5. Estado do projeto após continuação

**Dia 2: Em processo (continuação documentada).**

A base de avaliação semântica e o registo de aprendizagem continuam operacionais no código atual. O próximo passo está claramente delimitado: transformar o avaliador numa avaliação por 4 critérios, com validação por testes no Dia 3.

Artefactos de documentação desta continuação:
- `DOCUMENTACAO/DIARIO_DE_DESENVOLVIMENTO/DIA_02.md` (secção 9)
- `DOCUMENTACAO/PLANO_NOVAS_FUNCOES.md`
