
import re
import unicodedata


class Language:

    def normalize(self, text):
        text = text.lower().strip()

        # Separar palavras ligadas por hífen
        text = re.sub(r"[-‐‑‒–—]", " ", text)

        # Remover acentos
        text = unicodedata.normalize("NFD", text)

        text = "".join(
            character
            for character in text
            if unicodedata.category(character) != "Mn"
        )

        # Remover pontuação
        text = re.sub(r"[^\w\s]", "", text)

        # Remover espaços repetidos
        text = re.sub(r"\s+", " ", text)

        return text.strip()

    def tokenize(self, text):
        return self.normalize(text).split()

    def remove_stopwords(self, words):
        stopwords = {
            "a", "o", "as", "os",
            "um", "uma", "uns", "umas",
            "de", "do", "da", "dos", "das",
            "em", "no", "na", "nos", "nas",
            "e", "ou", "que",
            "qual", "quais", "quem",
            "me", "te", "se",
            "ser", "tem",
            "para", "por", "com",
            "diz", "mostra"
        }

        return [
            word for word in words
            if word not in stopwords
        ]

    def analyze(self, text):
        words = self.tokenize(text)
        important_words = self.remove_stopwords(words)

        return {
            "original": text,
            "normalized": self.normalize(text),
            "words": words,
            "important_words": important_words
        }
