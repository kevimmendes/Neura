
from core.conversation_context import ConversationContext


def main():
    print("=" * 45)
    print("   NEURA - CONVERSATION CONTEXT TEST")
    print("=" * 45)

    context = ConversationContext()

    print("\n[1] A guardar uma interação...")

    context.add_interaction(
        "O que são redes neuronais?",
        "São modelos computacionais inspirados no cérebro humano."
    )

    print("Interação guardada!")

    print("\n[2] A definir o assunto...")

    context.set_topic("Redes neuronais")

    print("Assunto:", context.get_topic())

    print("\n[3] A testar perguntas de seguimento...")

    questions = [
        "E como funciona?",
        "Para que serve?",
        "E quais são as vantagens?",
        "Explica melhor."
    ]

    for question in questions:
        print("\nPergunta:", question)
        print("É seguimento:", context.is_follow_up(question))
        print(
            "Pergunta contextualizada:",
            context.build_contextualized_question(question)
        )

    print("\n[4] A testar uma pergunta independente...")

    question = "Qual é a capital de Portugal?"

    print("Pergunta:", question)
    print("É seguimento:", context.is_follow_up(question))
    print(
        "Pergunta contextualizada:",
        context.build_contextualized_question(question)
    )

    print("\n[5] A consultar o histórico...")

    for item in context.get_history():
        print("\nUtilizador:", item["user"])
        print("NEURA:", item["assistant"])

    print("\nTeste concluído!")


if __name__ == "__main__":
    main()
