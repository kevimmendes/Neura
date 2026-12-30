
from core.morphology import Morphology


def main():
    morphology = Morphology()

    examples = [
        "funcionar",
        "funciona",
        "funcionam",
        "funcionou",
        "funcionamento",
        "funcionarão",
        "aprender",
        "aprendizagem",
        "aprendeu",
        "servem",
        "serviço"
    ]

    print("=" * 50)
    print("       NEURA - MORPHOLOGY TEST")
    print("=" * 50)

    print("\n[1] Testar palavras individuais")

    for word in examples:
        base = morphology.get_base_word(word)

        print(f"{word} -> {base}")

    print("\n[2] Testar palavras relacionadas")

    tests = [
        ("funciona", "funcionamento"),
        ("aprendeu", "aprendizagem"),
        ("serve", "serviço"),
        ("funciona", "computador")
    ]

    for word1, word2 in tests:
        result = morphology.are_related(word1, word2)

        print(f"{word1} + {word2} -> {result}")

    print("\n[3] Testar uma frase")

    sentence = [
        "as",
        "redes",
        "neuronais",
        "funcionam",
        "através",
        "da",
        "aprendizagem"
    ]

    normalized = morphology.normalize_words(sentence)

    print("Original:", sentence)
    print("Normalizada:", normalized)

    print("\nTeste concluído!")


if __name__ == "__main__":
    main()
