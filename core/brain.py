
from core.memory import Memory
from core.learning import Learning
from core.knowledge import Knowledge
from core.language import Language
from core.intent import Intent
from core.web_search import WebSearch


class Brain:

    def __init__(self):
        self.memory = Memory()
        self.learning = Learning()
        self.knowledge = Knowledge()
        self.language = Language()
        self.intent = Intent()
        self.web_search = WebSearch()

    def process(self, message):
        message = message.strip()

        if not message:
            return "Escreve alguma coisa para conversarmos."

        message_normalized = self.language.normalize(message)

        # 1. Procurar correções aprendidas
        corrections = self.learning.get_corrections()

        for correction in corrections:
            correction_id, original, corrected_answer = correction

            original_normalized = self.language.normalize(original)

            if original_normalized == message_normalized:
                response = corrected_answer
                self.memory.save_interaction(message, response)
                return response

        # 2. Reconhecer intenções
        detected_intent = self.intent.recognize(message)

        if detected_intent:
            response = self.intent.get_response(detected_intent)
            self.memory.save_interaction(message, response)
            return response

        # 3. Procurar na base de conhecimentos
        analysis = self.language.analyze(message)

        result = self.knowledge.search(
            analysis["important_words"]
        )

        if result:
            response = result[2]
            self.memory.save_interaction(message, response)
            return response

        # 4. Pesquisar na Internet
        print("\n[NEURA] Não encontrei na minha base de conhecimentos.")
        print("[NEURA] A pesquisar na Internet...")

        results = self.web_search.search(message)

        if results:
            response_lines = [
                "Encontrei estas informações na Internet:"
            ]

            for index, result in enumerate(results[:3], start=1):
                response_lines.append(
                    f"\n{index}. {result['title']}\n"
                    f"{result['description']}\n"
                    f"Fonte: {result['url']}"
                )

            response = "\n".join(response_lines)

        else:
            response = (
                "Não consegui encontrar resultados na Internet. "
                "Tenta novamente mais tarde."
            )

        self.memory.save_interaction(message, response)

        return response

    def close(self):
        self.memory.close()
        self.learning.close()
        self.knowledge.close()
