
import re
import unicodedata


class Intent:

    def __init__(self):
        self.intents = {
            "cumprimento": [
                "ola", "oi", "eae", "hey", "boas",
                "bom dia", "boa tarde", "boa noite"
            ],
            "perguntar_estado": [
                "tudo bem", "como estas",
                "como vai", "estas bem"
            ],
            "agradecimento": [
                "obrigado", "obrigada",
                "agradeco", "valeu", "thanks"
            ],
            "despedida": [
                "adeus", "ate logo",
                "ate amanha", "xau", "tchau",
                "vou sair"
            ]
        }

    def normalize(self, text):
        text = text.lower().strip()

        text = unicodedata.normalize("NFD", text)

        text = "".join(
            character
            for character in text
            if unicodedata.category(character) != "Mn"
        )

        text = re.sub(r"[^\w\s]", "", text)
        text = re.sub(r"\s+", " ", text)

        return text.strip()

    def recognize(self, message):
        message = self.normalize(message)

        for intent, examples in self.intents.items():
            for example in examples:
                if message == example:
                    return intent

        return None

    def get_response(self, intent):
        responses = {
            "cumprimento":
                "Olá! Como estás? Em que posso ajudar?",

            "perguntar_estado":
                "Estou a funcionar normalmente e pronto para conversar!",

            "agradecimento":
                "De nada! Estou aqui para ajudar.",

            "despedida":
                "Até à próxima! Foi bom conversar contigo."
        }

        return responses.get(
            intent,
            "Ainda não tenho uma resposta para isso."
        )
