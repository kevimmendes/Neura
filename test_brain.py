
from core.brain import Brain


def main():
    brain = Brain()

    print("================================")
    print("       NEURA - BRAIN TEST")
    print("================================")

    print("NEURA: Olá! Estou pronto para conversar.")
    print("NEURA: Escreve 'sair' para terminar.")

    try:
        while True:
            message = input("\nTu: ")

            if message.lower().strip() == "sair":
                print("\nNEURA: Até à próxima!")
                break

            response = brain.process(message)

            print(f"\nNEURA: {response}")

    finally:
        brain.close()


if __name__ == "__main__":
    main()
