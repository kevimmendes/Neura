
import pyttsx3


class Voice:

    def __init__(self):
        self.engine = pyttsx3.init()

        self.engine.setProperty("rate", 175)
        self.engine.setProperty("volume", 1.0)

        self.select_portuguese_voice()

    def select_portuguese_voice(self):
        voices = self.engine.getProperty("voices")

        for voice in voices:
            voice_info = (
                voice.id + " " + voice.name
            ).lower()

            if (
                "portuguese" in voice_info
                or "portugues" in voice_info
                or "pt-pt" in voice_info
                or "pt_br" in voice_info
            ):
                self.engine.setProperty("voice", voice.id)
                print(f"[VOICE] Voz selecionada: {voice.name}")
                return

        print("[VOICE] Não foi encontrada uma voz portuguesa.")
        print("[VOICE] Será utilizada a voz predefinida do Windows.")

    def speak(self, text):
        if not text:
            return

        print(f"NEURA: {text}")

        self.engine.say(text)
        self.engine.runAndWait()

    def stop(self):
        self.engine.stop()
