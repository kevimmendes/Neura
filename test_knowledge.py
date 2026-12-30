
from core.knowledge import Knowledge
from core.language import Language


def main():
    knowledge = Knowledge()
    language = Language()

    print("================================")
    print("     NEURA - KNOWLEDGE TEST")
    print("================================")

    print("\n[1] A guardar conhecimentos...")

    knowledge.save_knowledge(
        "Qual é a capital de França?",
        "A capital de França é Paris.",
        ["capital", "franca"]
    )

    knowledge.save_knowledge(
        "Qual é a capital de Portugal?",
        "A capital de Portugal é Lisboa.",
        ["capital", "portugal"]
    )

    print("Conhecimentos guardados!")

    print("\n[2] A pesquisar conhecimentos...")

    while True:
        question = input("\nTu: ")

        if question.lower().strip() == "sair":
            break

        analysis = language.analyze(question)

        print("\nPalavras importantes:")
        print(analysis["important_words"])

        result = knowledge.search(
            analysis["important_words"]
        )

        if result:
            print(f"\nNEURA: {result[2]}")
        else:
            print("\nNEURA: Ainda não conheço a resposta.")

    knowledge.close()
    print("\nTeste terminado.")


if __name__ == "__main__":
    main()
