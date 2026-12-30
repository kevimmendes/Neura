
import re

from core.language import Language


class AnswerGenerator:

    def __init__(self):
        self.language = Language()

        self.structure_terms = {
            "camada", "camadas",
            "neuronio", "neuronios",
            "entrada", "entradas",
            "saida", "saidas",
            "peso", "pesos",
            "vies", "vieses",
            "ligacao", "ligacoes",
            "oculta", "ocultas",
            "intermediaria", "intermediarias",
            "arquitetura", "estrutura",
            "componente", "componentes"
        }

        self.definition_terms = {
            "tipo", "modelo", "definicao",
            "significa", "conceito"
        }

        self.structure_order = {
            "entrada": 1,
            "oculta": 2,
            "intermediaria": 2,
            "saida": 3
        }

    def clean_text(self, text):
        """Remove elementos que não pertencem à explicação."""

        text = str(text).strip()

        # Remover datas no início das descrições.
        text = re.sub(
            r"^(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)"
            r"[a-z]*\.?\s+\d{1,2},?\s+\d{4}\s*[·:\-]?\s*",
            "",
            text,
            flags=re.IGNORECASE
        )

        # Remover datas no formato DD/MM/AAAA.
        text = re.sub(
            r"^\d{1,2}/\d{1,2}/\d{4}\s*[·:\-]?\s*",
            "",
            text
        )

        # Normalizar espaços.
        text = re.sub(r"\s+", " ", text)

        return text.strip()

    def split_sentences(self, text):

        text = self.clean_text(text)

        sentences = re.split(
            r"(?<=[.!?])\s+",
            text
        )

        return [
            sentence.strip()
            for sentence in sentences
            if len(sentence.strip()) > 20
        ]

    def extract_focus_question(self, question):
        """
        Obtém a pergunta mais recente.
        Permite distinguir o assunto daquilo
        que o utilizador pretende saber.
        """

        sentences = re.split(
            r"(?<=[.!?])\s+",
            question.strip()
        )

        if len(sentences) > 1:
            return sentences[-1].strip()

        return question.strip()

    def calculate_relevance(
        self,
        sentence,
        topic_keywords,
        focus_keywords,
        question_type
    ):

        sentence_words = set(
            self.language.tokenize(sentence)
        )

        topic_matches = topic_keywords.intersection(
            sentence_words
        )

        focus_matches = focus_keywords.intersection(
            sentence_words
        )

        topic_score = 0

        if topic_keywords:
            topic_score = (
                len(topic_matches) / len(topic_keywords)
            )

        focus_score = 0

        if focus_keywords:
            focus_score = (
                len(focus_matches) / len(focus_keywords)
            )

        score = (
            topic_score * 0.4
            + focus_score * 0.6
        )

        if question_type == "structure":

            structure_matches = (
                self.structure_terms.intersection(
                    sentence_words
                )
            )

            score += len(structure_matches) * 0.15

            definition_matches = (
                self.definition_terms.intersection(
                    sentence_words
                )
            )

            score -= len(definition_matches) * 0.08

        return max(score, 0)

    def get_structure_position(self, sentence):
        """Identifica a posição de uma camada na estrutura."""

        words = set(
            self.language.tokenize(sentence)
        )

        if "entrada" in words:
            return 1

        if (
            "oculta" in words
            or "ocultas" in words
            or "intermediaria" in words
            or "intermediarias" in words
        ):
            return 2

        if "saida" in words:
            return 3

        return 4

    def select_structure_sentences(self, candidates):
        """
        Seleciona informação sobre as diferentes
        partes de uma rede neural.
        """

        selected = []
        used_sentences = set()

        # Priorizar entrada, camadas ocultas e saída.
        candidates.sort(
            key=lambda item: (
                self.get_structure_position(
                    item["sentence"]
                ),
                -item["relevance"]
            )
        )

        for candidate in candidates:

            position = self.get_structure_position(
                candidate["sentence"]
            )

            # Ignorar frases sem informação estrutural.
            if position == 4:
                continue

            normalized = self.language.normalize(
                candidate["sentence"]
            )

            if normalized in used_sentences:
                continue

            used_sentences.add(normalized)
            selected.append(candidate)

            if len(selected) == 3:
                break

        # Se não existirem três frases estruturais,
        # aproveitar outras frases relevantes.
        if len(selected) < 3:

            remaining = sorted(
                candidates,
                key=lambda item: item["relevance"],
                reverse=True
            )

            for candidate in remaining:

                normalized = self.language.normalize(
                    candidate["sentence"]
                )

                if normalized in used_sentences:
                    continue

                used_sentences.add(normalized)
                selected.append(candidate)

                if len(selected) == 3:
                    break

        return selected

    def select_general_sentences(self, candidates):

        candidates.sort(
            key=lambda item: item["relevance"],
            reverse=True
        )

        selected = []
        used_sentences = set()

        for candidate in candidates:

            normalized = self.language.normalize(
                candidate["sentence"]
            )

            if normalized in used_sentences:
                continue

            used_sentences.add(normalized)
            selected.append(candidate)

            if len(selected) == 3:
                break

        return selected

    def generate(self, question, search_results):

        if not search_results:
            return {
                "answer": (
                    "Não encontrei informação suficiente "
                    "para responder."
                ),
                "sources": []
            }

        focus_question = self.extract_focus_question(
            question
        )

        topic_analysis = self.language.analyze(question)

        focus_analysis = self.language.analyze(
            focus_question
        )

        topic_keywords = set(
            topic_analysis["important_words"]
        )

        focus_keywords = set(
            focus_analysis["important_words"]
        )

        focus_keywords -= {
            "qual", "quais", "como",
            "porque", "por", "que",
            "seu", "sua", "seus", "suas",
            "ele", "ela", "isso"
        }

        question_type = focus_analysis["question_type"]

        candidates = []

        for result in search_results:

            description = result.get(
                "description",
                ""
            )

            title = result.get(
                "title",
                "Sem título"
            )

            if not description:
                continue

            sentences = self.split_sentences(
                description
            )

            for sentence in sentences:

                relevance = self.calculate_relevance(
                    sentence,
                    topic_keywords,
                    focus_keywords,
                    question_type
                )

                if relevance > 0:

                    candidates.append({
                        "sentence": sentence,
                        "relevance": relevance,
                        "title": title,
                        "url": result.get("url", "")
                    })

        if question_type == "structure":

            selected = self.select_structure_sentences(
                candidates
            )

        else:

            selected = self.select_general_sentences(
                candidates
            )

        if not selected:

            return {
                "answer": (
                    "Encontrei páginas relacionadas com a tua "
                    "pergunta, mas ainda não consegui extrair "
                    "informação suficiente para construir "
                    "uma resposta."
                ),
                "sources": []
            }

        answer_parts = [
            item["sentence"]
            for item in selected
        ]

        answer = " ".join(answer_parts)

        sources = []
        used_urls = set()

        for item in selected:

            url = item["url"]

            if url and url not in used_urls:

                used_urls.add(url)

                sources.append({
                    "title": item["title"],
                    "url": url
                })

        return {
            "answer": answer,
            "sources": sources
        }
