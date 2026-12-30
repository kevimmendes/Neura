# NEURA — DIÁRIO DE DESENVOLVIMENTO

# DIA 01 — PRIMEIRAS REDES NEURONAIS

**Projeto:** NEURA — Personal Artificial Intelligence  
**Data:** 29/12/2026  
**Área:** Inteligência Artificial e Redes Neuronais  
**Linguagem de programação:** Python  
**Estado:** Primeiras redes neuronais desenvolvidas e testadas.

---

# 1. Objetivo do dia

Neste primeiro dia de desenvolvimento, o principal objetivo foi começar a construir o cérebro artificial do NEURA a partir do zero.

A ideia não era utilizar um modelo de inteligência artificial já existente, mas sim compreender como funciona uma rede neuronal e desenvolver os primeiros componentes responsáveis pelo processamento e aprendizagem de informações.

Para isso, comecei por estudar os conceitos fundamentais das redes neuronais artificiais e implementei duas redes diferentes em Python.

A primeira foi um Perceptron simples e a segunda foi uma rede neuronal multicamada.

---

# 2. O que é uma rede neuronal artificial?

Uma rede neuronal artificial é um sistema matemático inspirado, de forma simplificada, no funcionamento dos neurónios do cérebro humano.

No cérebro biológico existem neurónios que recebem sinais, processam informações e comunicam com outros neurónios.

Nas redes neuronais artificiais, são utilizados modelos matemáticos chamados neurónios artificiais.

Estes neurónios recebem valores numéricos, realizam cálculos e produzem resultados.

Quando vários neurónios são organizados e ligados entre si, formam uma rede neuronal.

Uma rede neuronal pode ser treinada para reconhecer padrões, classificar informações e realizar previsões.

**Importante:** os neurónios artificiais não são células biológicas. São unidades matemáticas que utilizam cálculos para processar informação.

## 2.1. Como é organizada uma rede neuronal?

Uma rede neuronal pode ser constituída por diferentes camadas.

### Camada de entrada (Input Layer)

É a camada responsável por receber os dados que serão processados pela rede.

Por exemplo, pode receber números, características de uma imagem ou outras informações transformadas em valores numéricos.

### Camada escondida (Hidden Layer)

É uma camada intermédia responsável por realizar cálculos e ajudar a rede a identificar padrões nos dados.

Pode existir uma ou várias camadas escondidas, dependendo da arquitetura da rede.

### Camada de saída (Output Layer)

É a camada responsável por produzir o resultado final da rede neuronal.

Esse resultado pode representar uma classificação, uma previsão ou outro tipo de informação.

---

# 3. Primeira rede neuronal — Perceptron

O primeiro modelo desenvolvido foi um Perceptron.

O Perceptron é um dos modelos mais simples de neurónios artificiais e pode ser utilizado para resolver problemas de classificação binária.

Uma classificação binária significa que o modelo tem de escolher entre duas possibilidades, normalmente representadas por 0 e 1.

## 3.1. Componentes do Perceptron

O nosso primeiro Perceptron utiliza os seguintes elementos:

- Dois valores de entrada (Inputs).
- Dois pesos (Weights).
- Um Bias.
- Uma taxa de aprendizagem (Learning Rate).
- Uma função de ativação (Activation Function).

Cada componente tem uma função específica no funcionamento do neurónio.

## 3.2. Valores de entrada (Inputs)

Os valores de entrada são os dados recebidos pelo neurónio.

No nosso primeiro modelo utilizámos duas entradas:

- `x1`: primeira entrada.
- `x2`: segunda entrada.

Estes valores representam as informações que o neurónio vai processar.

No primeiro teste utilizámos valores binários:

- `0`: falso.
- `1`: verdadeiro.

Exemplo:

```python
x1 = 1
x2 = 0
```

Neste caso, o neurónio recebe dois valores diferentes e utiliza-os nos seus cálculos.

## 3.3. Pesos (Weights)

Os pesos são valores numéricos que determinam a influência de cada entrada no resultado final.

Cada entrada possui um peso associado:

- `w1`: peso da primeira entrada.
- `w2`: peso da segunda entrada.

Exemplo:

```python
w1 = 0.5
w2 = 0.8
```

O neurónio multiplica cada entrada pelo respetivo peso.

A operação é:

```python
resultado = (x1 * w1) + (x2 * w2)
```

Os pesos são importantes porque permitem que a rede atribua diferentes níveis de influência às informações recebidas.

### Como os pesos aprendem?

Durante o treino, os pesos podem ser alterados através de um algoritmo de aprendizagem.

Quando o neurónio produz uma resposta incorreta, o algoritmo utiliza o erro para calcular os ajustes necessários.

Desta forma, os pesos vão sendo modificados para melhorar as previsões.

## 3.4. Bias (Viés)

O Bias é um valor adicional utilizado no cálculo do neurónio.

A sua função é permitir ajustar o resultado independentemente dos valores de entrada.

Por exemplo:

```python
resultado = (x1 * w1) + (x2 * w2) + bias
```

Imaginando que:

```python
x1 = 1
x2 = 0

w1 = 0.5
w2 = 0.8

bias