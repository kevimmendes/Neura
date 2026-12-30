# NEURA — Relatório de Desenvolvimento
## Dia 2 — 30/12/2026

### 1. Objetivo do dia
Continuar o desenvolvimento da inteligência da NEURA, melhorando a capacidade de reconhecer conceitos, relacionar palavras e avaliar as respostas produzidas.

### 2. Trabalho realizado

**2.1. Desenvolvimento da semântica**
- Expansão do dicionário de sinónimos.
- Adição de relações entre palavras como «reconhecer» e «identificar».
- Adição de relações entre «padrão», «modelo» e «regularidade».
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

**Dia 2 Em processo.**

Os testes de correspondência directa e semântica foram aprovados.

**Próxima sessão:** continuar o desenvolvimento do avaliador inteligente, mantendo a arquitetura sem dependência de APIs externas de modelos de linguagem.