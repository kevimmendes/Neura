
import queue
import threading
import re

from pynput import keyboard

from core.brain import Brain
from core.voice import Voice
from core.voice_input import VoiceInput


events = queue.Queue()


def remove_sources(text):
    """
    Remove a secção de fontes antes de enviar
    a resposta para a voz.
    """

    text = re.split(
        r"\n\s*Fontes\s*:",
        text,
        maxsplit=1,
        flags=re.IGNORECASE
    )[0]

    # Remove URLs que possam aparecer no texto
    text = re.sub(
        r"https?://\S+",
        "",
        text
    )

    return text.strip()


def text_input_worker():
    """Recebe mensagens escritas no terminal."""

    while True:
        try:
            message = input("\nTu (texto): ").strip()
            events.put(("text", message))

            if message.lower() == "sair":
                return

        except EOFError:
            events.put(("exit", None))
            return


def main():
    print("=" * 45)
    print("              NEURA")
    print("=" * 45)
    print("Modo texto: escreve uma mensagem e carrega Enter.")
    print("Modo fala: mantém RShift premido enquanto falas.")
    print("Ao largar RShift, a mensagem será enviada.")
    print("Escreve 'sair' para terminar.")
    print("=" * 45)

    brain = Brain()
    voice = Voice()

    try:
        voice_input = VoiceInput()
    except Exception as error:
        print(f"\n[AVISO] Reconhecimento de voz indisponível: {error}")
        voice_input = None

    right_shift_pressed = False

    def on_press(key):
        nonlocal right_shift_pressed

        if key == keyboard.Key.shift_r and not right_shift_pressed:
            right_shift_pressed = True
            events.put(("ptt_start", None))

    def on_release(key):
        nonlocal right_shift_pressed

        if key == keyboard.Key.shift_r and right_shift_pressed:
            right_shift_pressed = False
            events.put(("ptt_stop", None))

    listener = keyboard.Listener(
        on_press=on_press,
        on_release=on_release
    )

    listener.start()

    input_thread = threading.Thread(
        target=text_input_worker,
        daemon=True
    )
    input_thread.start()

    running = True

    try:
        while running:
            try:
                event_type, data = events.get(timeout=0.1)
            except queue.Empty:
                continue

            if event_type == "text":
                message = data

                if message.lower() == "sair":
                    running = False
                    continue

                if not message:
                    continue

                response = brain.process(message)

                spoken_response = remove_sources(response)
                voice.speak(spoken_response)

            elif event_type == "ptt_start":
                if voice_input is None:
                    print("\n[NEURA] O reconhecimento de voz não está disponível.")
                    continue

                try:
                    voice_input.start_recording()
                except Exception as error:
                    print(f"\n[NEURA] Erro ao iniciar o microfone: {error}")

            elif event_type == "ptt_stop":
                if voice_input is None:
                    continue

                message = voice_input.stop_recording()

                if message:
                    print(f"\nTu (voz): {message}")

                    response = brain.process(message)

                    spoken_response = remove_sources(response)
                    voice.speak(spoken_response)

            elif event_type == "exit":
                running = False

    except KeyboardInterrupt:
        print("\n[NEURA] A terminar...")

    finally:
        listener.stop()

        if voice_input is not None:
            voice_input.close()

        voice.stop()
        brain.close()

        print("\n[NEURA] Encerrado.")


if __name__ == "__main__":
    main()
