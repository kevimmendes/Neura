
class Morphology:

    def __init__(self):

        self.word_families = {
            "funcionar": {
                "funcionar",
                "funciona",
                "funcionam",
                "funcionei",
                "funcionou",
                "funcionava",
                "funcionavam",
                "funcionando",
                "funcionamento",
                "funcionarão"
            },

            "ser": {
                "ser",
                "sou",
                "és",
                "é",
                "somos",
                "são",
                "era",
                "eram",
                "sido"
            },

            "ter": {
                "ter",
                "tenho",
                "tens",
                "tem",
                "temos",
                "têm",
                "tinha",
                "tinham",
                "teve",
                "tiveram"
            },

            "constituir": {
                "constituir",
                "constitui",
                "constituem",
                "constituiu",
                "constituído",
                "constituída",
                "constituídos",
                "constituídas",
                "constituição"
            },

            "servir": {
                "servir",
                "serve",
                "servem",
                "serviu",
                "serviam",
                "servindo",
                "serviço",
                "serviços"
            },

            "aprender": {
                "aprender",
                "aprendo",
                "aprende",
                "aprendem",
                "aprendeu",
                "aprendia",
                "aprendendo",
                "aprendizagem"
            }
        }

    def get_base_word(self, word):
        word = word.lower().strip()

        for base_word, variations in self.word_families.items():
            if word == base_word or word in variations:
                return base_word

        return word

    def normalize_words(self, words):
        return [
            self.get_base_word(word)
            for word in words
        ]

    def are_related(self, word1, word2):
        return (
            self.get_base_word(word1)
            == self.get_base_word(word2)
        )

    def get_family(self, word):
        base_word = self.get_base_word(word)

        return self.word_families.get(
            base_word,
            {word}
        )
