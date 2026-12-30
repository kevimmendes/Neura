
import re
import unicodedata


class ConversationContext:

    def __init__(self, max_history=10):
        self.max_history = max_history
        self.history = []
        self.current_topic = None

    def normalize(self, text):

        text = str(text).lower().strip()

        text = unicodedata.normalize("NFD", text)

        text = "".join(
            character
            for character in text
            if unicodedata.category(character) != "Mn"
        )

        text = re.sub(r"[^\w\s]", " ", text)
        text = re.sub(r"\s+", " ", text)

        return text.strip()

    def add_interaction(self, user_message, assistant_response):

        interaction = {
            "user": user_message,
            "assistant": assistant_response
        }

        self.history.append(interaction)

        if len(self.history) > self.max_history:
            self.history.pop(0)

    def set_topic(self, topic):

        if topic:
            self.current_topic = topic.strip()

    def get_topic(self):
        return self.current_topic

    def get_last_interaction(self):

        if not self.history:
            return None

        return self.history[-1]

    def get_history(self):
        return self.history.copy()

    def is_follow_up(self, message):

        message = self.normalize(message)

        follow_up_patterns = (
            "e como",
            "como funciona",
            "como funcionam",
            "para que serve",
            "para que servem",
            "e para que",
            "e quais",
            "e qual",
            "e porque",
            "e por que",
            "explica melhor",
            "explica mais",
            "fala mais",
            "mais sobre",
            "e isso",
            "isso funciona",
            "tambem",
            "e depois",
            "qual e a sua estrutura",
            "qual a sua estrutura",
            "e a sua estrutura",
            "a sua estrutura",
            "sua estrutura",
            "qual e o seu funcionamento",
            "qual o seu funcionamento",
            "como e constituido",
            "como e constituida",
            "quais sao as suas partes",
            "quais sao os seus componentes"
        )

        if message in {
            "e isso",
            "e ele",
            "e ela",
            "por que",
            "porque"
        }:
            return True

        return any(
            message == pattern
            or message.startswith(pattern + " ")
            for pattern in follow_up_patterns
        )

    def build_contextualized_question(self, message):

        if not self.is_follow_up(message):
            return message

        topic = self.current_topic

        if not topic and self.history:
            topic = self.history[-1]["user"]

        if not topic:
            return message

        return f"{topic} {message}"

    def clear(self):

        self.history.clear()
        self.current_topic = None
