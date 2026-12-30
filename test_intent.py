
from core.intent import Intent


def main():
    intent_system = Intent()

    print("================================")
    print("      NEURA - INTENT TEST")
    print("================================")

    print("Escreve 'sair' para terminar.")

    while True:
        message = input("\nTu: ")

        if message.lower().strip() == "sair":
            break

        intent = intent_system.recognize(message)

        if intent:
            response = intent_system.get_response(intent)
            print(f"\nIntenção: {intent}")
            print(f"NEURA: {response}")
        else:
            print("\nNEURA: Ainda não reconheço essa intenção.")

    print("\nTeste terminado.")


if __name__ == "__main__":
    main()
