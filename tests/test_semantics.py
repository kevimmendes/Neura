
from core.semantics import Semantics


def main():
    semantics = Semantics()

    print("=" * 50)
    print("       NEURA - SEMANTICS TEST")
    print("=" * 50)

    print("\n[1] Testar palavras semelhantes")

    tests = [
        ("funcionar", "trabalhar"),
        ("funcionar", "operar"),
        ("computador", "pc"),
        ("explicar", "descrever"),
        ("rapido", "veloz"),
        ("computador", "banana")
    ]

    for word1, word2 in tests:
        result = semantics.are_related(word1, word2)

        print(f"{word1} + {word2} -> {result}")

    print("\n[2] Expandir palavras")

    words = [
        "computador",
        "funcionar",
        "explicar"
    ]

    expanded = semantics.expand_words(words)

    print("Original:", words)
    print("Expandido:", expanded)

    print("\n[3] Comparar frases")

    sentence1 = "Como funciona um computador?"
    sentence2 = "Como trabalha um PC?"

    similarity = semantics.compare_sentences(
        sentence1,
        sentence2
    )

    print("Frase 1:", sentence1)
    print("Frase 2:", sentence2)
    print(f"Semelhança: {similarity:.2f}")

    print("\n[4] Comparar frases diferentes")

    sentence3 = "Qual é a capital de Portugal?"

    similarity2 = semantics.compare_sentences(
        sentence1,
        sentence3
    )

    print("Frase 1:", sentence1)
    print("Frase 2:", sentence3)
    print(f"Semelhança: {similarity2:.2f}")

    print("\nTeste concluído!")


if __name__ == "__main__":
    main()
