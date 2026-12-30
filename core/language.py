
import re
import unicodedata

from core.morphology import Morphology


class Language:

    def __init__(self):
        self.morphology = Morphology()

        self.stopwords = {
            "a", "o", "as", "os",
            "um", "uma", "uns", "umas",
            "de", "do", "da", "dos", "das",
            "em", "no", "na", "nos", "nas",
            "e", "ou", "que",
            "me", "te", "se",
            "para", "por", "com",
            "ao", "aos", "à", "às",
            "este", "esta", "isso",
            "esse", "essa", "isto",
            "sua", "seu", "suas", "seus"
        }

        self.question_words = {
            "quem", "que", "qual", "quais",
            "quando", "onde", "como",
            "porque", "quanto", "quantos",
            "quantas"
        }

        self.question_patterns = {
            "definition": (
                "o que e",
                "o que sao",
                "que significa",
                "o que significa",
                "define"
            ),

            "explanation": (
                "como funciona",
                "como funcionam",
                "como acontece",
                "como acontecem",
                "porque",
                "por que"
            ),

            "purpose": (
                "para que serve",
                "para que servem",
                "qual e a funcao",
                "qual e o objetivo"
            ),

            "structure": (
                "qual e a estrutura",
                "qual e a sua estrutura",
                "qual a estrutura",
                "qual a sua estrutura",
                "e a sua estrutura",
                "a sua estrutura",
                "sua estrutura",
                "como e constituido",
                "como e constituida",
                "como e constituido por",
                "como e constituida por",
                "do que e feito",
                "do que e feita",
                "do que e formado",
                "do que e formada",
                "quais sao as suas partes",
                "quais sao os seus componentes"
            )
        }

        self.request_patterns = (
            "explica",
            "explica me",
            "mostra",
            "ensina",
            "diz me",
            "fala sobre",
            "conta me",
            "descreve",
            "resume"
        )

    def normalize(self, text):

        text = str(text).lower().strip()
        text = re.sub(r"[-‐-‒–—]", " ", text)

        text = unicodedata.normalize("NFD", text)

        text = "".join(
            character
            for character in text
            if unicodedata.category(character) != "Mn"
        )

        text = re.sub(r"[^\w\s]", " ", text)
        text = re.sub(r"\s+", " ", text)

        return text.strip()

    def tokenize(self, text):
        return self.normalize(text).split()

    def remove_stopwords(self, words):

        return [
            word
            for word in words
            if word not in self.stopwords
        ]

    def identify_question_type(self, normalized_text):

        for question_type, patterns in self.question_patterns.items():

            for pattern in patterns:

                if (
                    normalized_text == pattern
                    or normalized_text.startswith(pattern + " ")
                ):
                    return question_type

        words = normalized_text.split()

        if words and words[0] in self.question_words:
            return "question"

        return None

    def identify_intent(self, normalized_text):

        question_type = self.identify_question_type(
            normalized_text
        )

        if question_type:
            return "question"

        words = normalized_text.split()

        for pattern in self.request_patterns:

            if (
                normalized_text == pattern
                or normalized_text.startswith(pattern + " ")
            ):
                return "request"

        if words and words[0] in {
            "explica",
            "ensina",
            "mostra",
            "descreve",
            "resume"
        }:
            return "request"

        return "statement"

    def analyze(self, text):

        normalized = self.normalize(text)

        words = self.tokenize(text)

        important_words = self.remove_stopwords(
            words
        )

        grouped_words = self.morphology.normalize_words(
            important_words
        )

        question_type = self.identify_question_type(
            normalized
        )

        intent = self.identify_intent(
            normalized
        )

        return {
            "original": text,
            "normalized": normalized,
            "words": words,
            "important_words": important_words,
            "grouped_words": grouped_words,
            "question_type": question_type,
            "intent": intent,
            "is_question": intent == "question",
            "is_request": intent == "request"
        }
