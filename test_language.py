
from core.language import Language


def main():
    language = Language()

    print("================================")
    print("       NEURA - LANGUAGE TEST")
    print("================================")

    while True:
        text = input("\nEscreve uma frase: ")

        if text.lower().strip() == "sair":
            break

        if not text.strip():
            continue

        result = language.analyze(text)

        print("\nTexto normalizado:")
        print(result["normalized"])

        print("\nPalavras identificadas:")
        print(result["words"])

        print("\nPalavras importantes:")
        print(result["important_words"])

    print("\nTeste terminado.")


if __name__ == "__main__":
    main()
