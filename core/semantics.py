
from core.language import Language
from core.morphology import Morphology


class Semantics:

    def __init__(self):
        self.language = Language()
        self.morphology = Morphology()

        self.synonyms = {
            "funcionar": {
                "trabalhar",
                "operar",
                "executar"
            },

            "computador": {
                "pc",
                "computador pessoal",
                "máquina"
            },

            "inteligencia": {
                "intelecto",
                "capacidade cognitiva"
            },

            "explicar": {
                "descrever",
                "esclarecer",
                "demonstrar"
            },

            "estrutura": {
                "composicao",
                "organizacao",
                "constituicao"
            },

            "aprender": {
                "estudar",
                "assimilar",
                "adquirir conhecimentos"
            },

            "rapido": {
                "veloz",
                "acelerado"
            },

            "grande": {
                "enorme",
                "gigante",
                "imenso"
            },

            "reconhecer": {
                "identificar",
                "detetar",
                "detectar"
            },

            "padrao": {
                "modelo",
                "regularidade",
                "configuracao"
            }
        }

    def get_synonyms(self, word):
        normalized = self.language.normalize(word)

        for base_word, variations in self.synonyms.items():

            if normalized == base_word:
                return variations.copy()

            if normalized in variations:
                return {base_word} | (
                    variations - {normalized}
                )

        return set()

    def get_base_word(self, word):
        normalized = self.language.normalize(word)

        return self.morphology.get_base_word(
            normalized
        )

    def are_related(self, word1, word2):
        word1 = self.get_base_word(word1)
        word2 = self.get_base_word(word2)

        if word1 == word2:
            return True

        synonyms1 = self.get_synonyms(word1)
        synonyms2 = self.get_synonyms(word2)

        if word2 in synonyms1:
            return True

        if word1 in synonyms2:
            return True

        return False

    def expand_words(self, words):
        expanded = set()

        for word in words:
            base_word = self.get_base_word(word)

            expanded.add(base_word)

            for synonym in self.get_synonyms(base_word):
                expanded.add(synonym)

        return sorted(expanded)

    def compare_sentences(self, sentence1, sentence2):
        words1 = self.language.analyze(sentence1)
        words2 = self.language.analyze(sentence2)

        expanded1 = set(
            self.expand_words(words1["important_words"])
        )

        expanded2 = set(
            self.expand_words(words2["important_words"])
        )

        if not expanded1 or not expanded2:
            return 0.0

        common = expanded1.intersection(expanded2)
        union = expanded1.union(expanded2)

        return len(common) / len(union)
