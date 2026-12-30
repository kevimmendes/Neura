
import re
import unicodedata


class LanguageBuilder:

    def __init__(self):

        self.structure_patterns = {
            "entrada": [
                r"camada\s+de\s+entrada",
                r"camadas\s+de\s+entrada",
                r"nos\s+de\s+entrada"
            ],

            "ocultas": [
                r"camadas?\s+ocultas?",
                r"camadas?\s+intermediarias?",
                r"camadas?\s+escondidas",
                r"nos\s+escondidos"
            ],

            "saida": [
                r"camada\s+de\s+saida",
                r"camadas\s+de\s+saida",
                r"nos\s+de\s+saida"
            ]
        }

        self.functional_terms = {
            "entrada": [
                "recebe", "recebem", "receber",
                "introduz", "introduzem",
                "representa", "representam",
                "representando", "dados", "padroes"
            ],

            "ocultas": [
                "processamento", "processa", "processam",
                "extracao", "extrai", "extraem",
                "transforma", "transformam",
                "calcula", "calculam",
                "representacoes", "caracteristicas",
                "feito", "realizado"
            ],

            "saida": [
                "apresenta", "apresentam",
                "produz", "produzem",
                "resultado", "resultados",
                "conclui", "concluem",
                "classifica", "classificam",
                "computar"
            ]
        }

        self.component_terms = [
            "neuronio", "neuronios",
            "peso", "pesos",
            "vies", "vieses",
            "bias",
            "ligacao", "ligacoes",
            "funcao de ativacao",
            "funcoes de ativacao"
        ]

        self.component_action_terms = [
            "aprende", "aprendem",
            "ajusta", "ajustam",
            "multiplica", "multiplicam",
            "calcula", "calculam",
            "ativa", "ativam",
            "determina", "determinam",
            "liga", "ligam",
            "utiliza", "utilizam"
        ]

        self.rejected_component_terms = [
            "tutorial",
            "abordagem simples",
            "numero ideal",
            "numeros ideais",
            "aprenda",
            "exploramos",
            "descobrimos"
        ]

    def normalize(self, text):

        text = str(text).lower()

        # Retirar acentos sem alterar as posições dos caracteres.
        normalized = ""

        for character in text:

            decomposed = unicodedata.normalize(
                "NFD",
                character
            )

            normalized += "".join(
                char
                for char in decomposed
                if unicodedata.category(char) != "Mn"
            )

        return normalized

    def clean_fact(self, fact):

        if not fact:
            return ""

        fact = str(fact).strip()

        fact = re.sub(
            r"\s+",
            " ",
            fact
        )

        return fact.strip(" ,;:.!?")

    def split_sentences(self, text):

        text = str(text).strip()

        parts = re.split(
            r"(?<=[.!?;])\s+|;\s*",
            text
        )

        return [
            part.strip()
            for part in parts
            if len(part.strip()) > 15
        ]

    def find_categories(self, sentence):

        normalized = self.normalize(sentence)

        found = []

        for category, patterns in self.structure_patterns.items():

            for pattern in patterns:

                if re.search(
                    pattern,
                    normalized,
                    re.IGNORECASE
                ):
                    found.append(category)
                    break

        return found

    def identify_category(self, sentence):

        categories = self.find_categories(sentence)

        # Uma frase que menciona várias camadas não deve
        # ser utilizada como explicação de apenas uma delas.
        if len(categories) != 1:
            return None

        return categories[0]

    def has_function_information(self, sentence, category):

        normalized = self.normalize(sentence)

        return any(
            term in normalized
            for term in self.functional_terms[category]
        )

    def extract_fragment(self, sentence, category):

        normalized = self.normalize(sentence)

        for pattern in self.structure_patterns[category]:

            match = re.search(
                pattern,
                normalized,
                re.IGNORECASE
            )

            if not match:
                continue

            fragment = sentence[match.end():].strip()

            fragment = re.sub(
                r"^[\s,:-]*(?:(?:em\s+que)|onde|que|com)\s*",
                "",
                fragment,
                flags=re.IGNORECASE
            )

            return self.clean_fact(fragment)

        return ""

    def extract_components(self, sentences):

        for sentence in sentences:

            normalized = self.normalize(sentence)

            # Não aceitar frases promocionais ou tutoriais.
            if any(
                term in normalized
                for term in self.rejected_component_terms
            ):
                continue

            has_component = any(
                term in normalized
                for term in self.component_terms
            )

            has_action = any(
                term in normalized
                for term in self.component_action_terms
            )

            if not has_component or not has_action:
                continue

            if len(sentence.split()) < 7:
                continue

            return self.clean_fact(sentence)

        return ""

    def extract_structure_facts(self, search_results):

        facts = {
            "entrada": "",
            "ocultas": "",
            "saida": "",
            "componentes": ""
        }

        all_sentences = []

        for result in search_results:

            description = result.get(
                "description",
                ""
            )

            if not description:
                continue

            sentences = self.split_sentences(
                description
            )

            all_sentences.extend(sentences)

            for sentence in sentences:

                category = self.identify_category(
                    sentence
                )

                if not category:
                    continue

                if facts[category]:
                    continue

                if not self.has_function_information(
                    sentence,
                    category
                ):
                    continue

                fragment = self.extract_fragment(
                    sentence,
                    category
                )

                if fragment:
                    facts[category] = fragment

        facts["componentes"] = self.extract_components(
            all_sentences
        )

        return facts

    def build_entry_sentence(self, fact):

        fact = self.clean_fact(fact)
        normalized = self.normalize(fact)

        if not fact:
            return ""

        if normalized.startswith("as unidades recebem"):
            fact = re.sub(
                r"^as unidades recebem",
                "recebe",
                fact,
                flags=re.IGNORECASE
            )
            return f"A camada de entrada {fact}."

        if normalized.startswith("unidades recebem"):
            fact = re.sub(
                r"^unidades recebem",
                "recebe",
                fact,
                flags=re.IGNORECASE
            )
            return f"A camada de entrada {fact}."

        if normalized.startswith("recebe"):
            return f"A camada de entrada {fact}."

        if normalized.startswith("recebem"):
            return f"Na camada de entrada, {fact}."

        if normalized.startswith("representando"):
            return f"A camada de entrada contém unidades {fact}."

        return f"A camada de entrada é a parte que {fact}."

    def build_hidden_sentence(self, fact):

        fact = self.clean_fact(fact)
        normalized = self.normalize(fact)

        if not fact:
            return ""

        if normalized.startswith("e feito"):
            return f"Nas camadas ocultas, {fact}."

        if normalized.startswith("e realizado"):
            return f"Nas camadas ocultas, {fact}."

        if normalized.startswith("processam"):
            return f"As camadas ocultas {fact}."

        if normalized.startswith("processa"):
            return f"As camadas ocultas {fact}."

        if normalized.startswith("transformam"):
            return f"As camadas ocultas {fact}."

        if normalized.startswith("consistem"):
            return f"As camadas ocultas {fact}."

        return f"Nas camadas ocultas, {fact}."

    def build_output_sentence(self, fact):

        fact = self.clean_fact(fact)
        normalized = self.normalize(fact)

        if not fact:
            return ""

        if normalized.startswith("responsavel por"):
            return f"A camada de saída é {fact}."

        if normalized.startswith("conclui e apresenta"):
            return (
                "A camada de saída conclui o processamento "
                "e apresenta o resultado final."
            )

        if normalized.startswith("apresenta"):
            return f"A camada de saída {fact}."

        if normalized.startswith("produz"):
            return f"A camada de saída {fact}."

        if normalized.startswith("e responsavel"):
            return f"A camada de saída {fact}."

        return f"Na camada de saída, {fact}."

    def build_structure_answer(self, facts):

        parts = []

        entrada = self.build_entry_sentence(
            facts.get("entrada")
        )

        ocultas = self.build_hidden_sentence(
            facts.get("ocultas")
        )

        saida = self.build_output_sentence(
            facts.get("saida")
        )

        componentes = self.clean_fact(
            facts.get("componentes")
        )

        if entrada:
            parts.append(entrada)

        if ocultas:
            parts.append(ocultas)

        if saida:
            parts.append(saida)

        if componentes:
            component_text = (
                componentes[0].lower() + componentes[1:]
                if componentes
                else ""
            )

            parts.append(
                f"Relativamente aos componentes, {component_text}."
            )

        if not parts:
            return (
                "Ainda não encontrei informação suficiente "
                "para explicar a estrutura."
            )

        return " ".join(parts)

    def build_answer(self, facts, question_type):

        if question_type == "structure":
            return self.build_structure_answer(facts)

        return (
            "Ainda não existe um método de construção "
            "para este tipo de pergunta."
        )
