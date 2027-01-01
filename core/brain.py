
from core.memory import Memory
from core.learning import Learning
from core.knowledge import Knowledge
from core.language import Language
from core.intent import Intent
from core.web_search import WebSearch
from core.answer_generator import AnswerGenerator
from core.conversation_context import ConversationContext
from core.semantics import Semantics
from core.pc_controller import PCController


class Brain:

    def __init__(self):
        self.memory = Memory()
        self.learning = Learning()
        self.knowledge = Knowledge()
        self.language = Language()
        self.intent = Intent()
        self.web_search = WebSearch()
        self.answer_generator = AnswerGenerator()
        self.semantics = Semantics()
        self.pc_controller = PCController()

        self.context = ConversationContext()

    def save_response(self, message, response):
        """Guarda a interação na memória e no contexto."""

        self.memory.save_interaction(message, response)

        self.context.add_interaction(
            message,
            response
        )

        return response

    def process(self, message):
        message = message.strip()

        if not message:
            return "Escreve alguma coisa para conversarmos."

        message_normalized = self.language.normalize(message)

        # 1. Procurar correções aprendidas
        corrections = self.learning.get_corrections()

        for correction in corrections:
            correction_id, original, corrected_answer = correction

            original_normalized = self.language.normalize(
                original
            )

            if original_normalized == message_normalized:
                return self.save_response(
                    message,
                    corrected_answer
                )

        # 2. Comandos de controlo do PC (antes de intents/contexto/web)
        pc_result = self.pc_controller.execute_command(message)
        if isinstance(pc_result, dict) and pc_result.get("action") not in {None, "none"}:
            response = pc_result.get("message") or "Comando executado."
            if not pc_result.get("ok"):
                err = pc_result.get("error")
                if err and str(err) not in str(response):
                    response = f"{response} ({err})"
            data = pc_result.get("data")
            if pc_result.get("ok") and isinstance(data, dict):
                action = str(pc_result.get("action") or "")
                if action == "list_dir" and isinstance(data.get("items"), list):
                    items = data["items"]
                    preview = []
                    for item in items[:10]:
                        if isinstance(item, dict):
                            name = item.get("name") or item.get("path") or "?"
                            kind = item.get("type") or ""
                            preview.append(f"{name} ({kind})" if kind else str(name))
                        else:
                            preview.append(str(item))
                    if preview:
                        response = response + "\n" + "\n".join(f"- {p}" for p in preview)
                    remaining = len(items) - len(preview)
                    if remaining > 0:
                        response = response + f"\n- ... (+{remaining})"
                elif action == "screenshot" and data.get("path"):
                    response = response + f"\nFicheiro: {data.get('path')}"
                elif action == "screen_size" and data.get("width") and data.get("height"):
                    response = response + f" ({data.get('width')}x{data.get('height')})"
                elif action in {"active_window", "get_active_window"} and data.get("title"):
                    response = response + f": {data.get('title')}"
                elif action in {"mouse_position", "get_position"} and data.get("x") is not None:
                    response = response + f" ({data.get('x')}, {data.get('y')})"
            return self.save_response(message, response)

        # 3. Reconhecer intenções
        detected_intent = self.intent.recognize(message)

        if detected_intent:
            response = self.intent.get_response(
                detected_intent
            )

            return self.save_response(
                message,
                response
            )

        # 4. Identificar perguntas de seguimento
        has_context = (
            self.context.get_topic() is not None
            or self.context.get_last_interaction() is not None
        )

        is_follow_up = (
            has_context
            and self.context.is_follow_up(message)
        )

        if is_follow_up:
            contextualized_question = (
                self.context.build_contextualized_question(
                    message
                )
            )

            print(
                f"\n[NEURA] Contexto identificado: "
                f"{self.context.get_topic()}"
            )

        else:
            contextualized_question = message

            self.context.set_topic(message)

        # 5. Analisar a linguagem
        analysis = self.language.analyze(
            contextualized_question
        )

        # 6. Expandir palavras através da semântica
        expanded_words = self.semantics.expand_words(
            analysis["important_words"]
        )

        print(
            "\n[NEURA] Análise linguística concluída."
        )

        print(
            f"[NEURA] Intenção: {analysis['intent']}"
        )

        print(
            f"[NEURA] Palavras importantes: "
            f"{analysis['important_words']}"
        )

        print(
            f"[NEURA] Conceitos relacionados: "
            f"{expanded_words}"
        )

        # 7. Procurar na base de conhecimentos
        result = self.knowledge.search(
            expanded_words
        )

        if result:
            response = result[2]

            return self.save_response(
                message,
                response
            )

        # 8. Pesquisar na Internet
        print(
            "\n[NEURA] Não encontrei essa informação "
            "na minha memória."
        )

        print(
            "[NEURA] A iniciar pesquisa na Internet..."
        )

        search_data = self.web_search.search(
            contextualized_question,
            max_results=5
        )

        if not search_data["success"]:
            response = (
                "Não consegui realizar a pesquisa na Internet. "
                "Verifica a tua ligação ou tenta novamente mais tarde."
            )

        elif not search_data["results"]:
            response = (
                "A pesquisa foi realizada, mas não encontrei "
                "resultados relevantes."
            )

        else:
            # 9. Gerar uma resposta
            generated_data = self.answer_generator.generate(
                contextualized_question,
                search_data["results"]
            )

            answer = generated_data["answer"]
            sources = generated_data["sources"]

            response_lines = [answer]

            if sources:
                response_lines.append("\nFontes:")

                for source in sources:
                    response_lines.append(
                        f"- {source['title']}\n"
                        f"  {source['url']}"
                    )

            response = "\n".join(response_lines)

        # 10. Guardar a interação
        return self.save_response(
            message,
            response
        )

    def close(self):
        self.memory.close()
        self.learning.close()
        self.knowledge.close()
