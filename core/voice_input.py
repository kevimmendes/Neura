
import json
import queue
from pathlib import Path

import sounddevice as sd
from vosk import Model, KaldiRecognizer


class VoiceInput:

    def __init__(self):
        project_dir = Path(__file__).resolve().parent.parent

        self.model_path = (
            project_dir / "models" / "vosk-model-small-pt-0.3"
        )

        if not self.model_path.exists():
            raise FileNotFoundError(
                f"Modelo Vosk não encontrado: {self.model_path}"
            )

        print("[VOICE INPUT] A carregar modelo de voz...")

        self.model = Model(str(self.model_path))
        self.sample_rate = 16000
        self.audio_queue = queue.Queue()
        self.stream = None
        self.recognizer = None

        print("[VOICE INPUT] Modelo carregado!")

    def audio_callback(self, indata, frames, time_info, status):
        if status:
            print(f"[AUDIO] {status}")

        self.audio_queue.put(bytes(indata))

    def start_recording(self):
        if self.stream is not None:
            return

        while not self.audio_queue.empty():
            try:
                self.audio_queue.get_nowait()
            except queue.Empty:
                break

        self.recognizer = KaldiRecognizer(
            self.model,
            self.sample_rate
        )

        self.stream = sd.RawInputStream(
            samplerate=self.sample_rate,
            blocksize=4000,
            dtype="int16",
            channels=1,
            callback=self.audio_callback
        )

        self.stream.start()
        print("\n[NEURA] A ouvir...")

    def stop_recording(self):
        if self.stream is None:
            return ""

        stream = self.stream
        self.stream = None

        try:
            stream.stop()
            stream.close()

            while not self.audio_queue.empty():
                try:
                    audio_data = self.audio_queue.get_nowait()
                    self.recognizer.AcceptWaveform(audio_data)
                except queue.Empty:
                    break

            result = json.loads(self.recognizer.FinalResult())
            recognized_text = result.get("text", "").strip()

            if recognized_text:
                print(f"[VOICE INPUT] Reconhecido: {recognized_text}")
            else:
                print("[VOICE INPUT] Não foi reconhecida nenhuma mensagem.")

            return recognized_text

        except Exception as error:
            print(f"[VOICE INPUT] Erro: {error}")
            return ""

    def close(self):
        if self.stream is not None:
            self.stop_recording()
