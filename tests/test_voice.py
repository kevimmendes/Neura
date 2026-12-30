
from core.voice import Voice


def main():
    voice = Voice()

    print("================================")
    print("       NEURA - VOICE TEST")
    print("================================")

    print("\nVozes disponíveis no Windows:")

    voices = voice.engine.getProperty("voices")

    for item in voices:
        print(f"- {item.name} | {item.id}")

    print("\nA testar a voz do NEURA...")

    voice.speak(
        "Olá! Sou o NEURA. "
        "O meu sistema de voz está a funcionar."
    )

    print("\nTeste terminado.")


if __name__ == "__main__":
    main()
