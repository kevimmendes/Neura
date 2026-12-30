
from core.voice_input import VoiceInput


def main():
    voice = VoiceInput()

    print("================================")
    print("    NEURA - VOICE INPUT TEST")
    print("================================")

    print("Fala perto do microfone.")
    print("Pressiona CTRL + C para terminar.")

    while True:
        recognized_text = voice.listen()

        if recognized_text:
            print(f"\nTU DISSESTE: {recognized_text}")


if __name__ == "__main__":
    main()
