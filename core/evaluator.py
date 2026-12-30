
import re
import unicodedata

from core.semantics import Semantics


class Evaluator:

    def __init__(self, learning):

        self.learning = learning
        self.semantics = Semantics()

        self.test_cases = []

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

    def tokenize(self, text):

        ignored_words = {
            "a", "o", "as", "os",
            "um", "uma", "uns", "umas",
            "de", "do", "da", "dos", "das",
            "em", "no", "na", "nos", "nas",
            "e", "ou", "que",
            "para", "por", "com",
            "ser", "sao",
            "ao", "aos",
            "se", "sua", "seu",
            "suas", "seus"
        }

        words = self.normalize(text).split()

        return {
            word
            for word in words
            if word not in ignored_words
            and len(word) > 2
        }

    def concepts_are_related(self, answer, concept):

        answer_words = self.tokenize(answer)
        concept_words = self.tokenize(concept)

        if not concept_words:
            return False

        for concept_word in concept_words:

            found = False

            for answer_word in answer_words:

                if self.semantics.are_related(
                    answer_word,
                    concept_word
                ):
                    found = True
                    break

            if not found:
                return False

        return True

    def add_test(
        self,
        question,
        expected_concepts,
        category="general"
    ):

        if not question or not expected_concepts:
            raise ValueError(
                "O teste precisa de uma pergunta e conceitos esperados."
            )

        self.test_cases.append({
            "question": question,
            "expected_concepts": list(expected_concepts),
            "category": category
        })

    def evaluate_answer(
        self,
        answer,
        expected_concepts
    ):

        if not answer or not expected_concepts:

            return {
                "score": 0.0,
                "matched": [],
                "missing": [],
                "success": False
            }

        matched = []
        missing = []

        for concept in expected_concepts:

            if self.concepts_are_related(answer, concept):
                matched.append(concept)
            else:
                missing.append(concept)

        score = (
            len(matched) / len(expected_concepts)
        ) * 100

        return {
            "score": round(score, 2),
            "matched": matched,
            "missing": missing,
            "success": score >= 70
        }

    def run_test(self, brain, test_case):

        question = test_case["question"]

        print(
            f"\n[AVALIADOR] Pergunta: {question}"
        )

        answer = brain.process(question)

        result = self.evaluate_answer(
            answer,
            test_case["expected_concepts"]
        )

        self.learning.record_evaluation(
            "teste_neura",
            result["score"],
            (
                f"Pergunta: {question} | "
                f"Categoria: {test_case['category']} | "
                f"Conceitos encontrados: {result['matched']} | "
                f"Conceitos em falta: {result['missing']}"
            )
        )

        return {
            "question": question,
            "answer": answer,
            "category": test_case["category"],
            **result
        }

    def run_all(self, brain):

        if not self.test_cases:
            return {
                "results": [],
                "average_score": 0.0,
                "total": 0
            }

        results = []

        print("\n================================")
        print("       NEURA - AVALIADOR")
        print("================================")

        for test_case in self.test_cases:

            result = self.run_test(
                brain,
                test_case
            )

            results.append(result)

            print(
                f"[AVALIADOR] Pontuação: "
                f"{result['score']}/100"
            )

            print(
                f"[AVALIADOR] Conceitos encontrados: "
                f"{result['matched']}"
            )

            print(
                f"[AVALIADOR] Conceitos em falta: "
                f"{result['missing']}"
            )

        average_score = round(
            sum(item["score"] for item in results)
            / len(results),
            2
        )

        return {
            "results": results,
            "average_score": average_score,
            "total": len(results)
        }
