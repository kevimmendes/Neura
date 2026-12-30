
from core.learning import Learning


def main():
    print("==============================")
    print("     NEURA - LEARNING TEST")
    print("==============================")

    learning = Learning()

    print("\n[1] A registar uma correção...")

    learning.save_correction(
        "A capital de França é Londres.",
        "A capital de França é Paris."
    )

    print("\n[2] A consultar correções...")

    corrections = learning.get_corrections()

    for correction_id, original, correction in corrections:
        print(f"\nID: {correction_id}")
        print(f"Resposta original: {original}")
        print(f"Resposta corrigida: {correction}")

    learning.close()

    print("\n==============================")
    print("       TESTE CONCLUIDO")
    print("==============================")


if __name__ == "__main__":
    main()
