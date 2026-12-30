
from core.language import Language


def main():
    language = Language()

    examples = [
        "O que são redes neuronais?",
        "Como é a sua estrutura?",
        "Como funcionam as redes neuronais?",
        "Para que servem?",
        "Explica como funciona um computador.",
        "A inteligência artificial está a evoluir.",
        "Qual é a capital de Portugal?",
        "Descreve o funcionamento de um motor."
    ]

    print("=" * 50)
    print("       NEURA - LANGUAGE ADVANCED TEST")
    print("=" * 50)

    for sentence in examples:
        result = language.analyze(sentence)

        print("\nFrase:", sentence)
        print("Palavras:", result["words"])
        print("Palavras importantes:", result["important_words"])
        print("Palavras agrupadas:", result["grouped_words"])
        print("Tipo de pergunta:", result["question_type"])
        print("Intenção:", result["intent"])
        print("É pergunta:", result["is_question"])
        print("É pedido:", result["is_request"])


if __name__ == "__main__":
    main()
