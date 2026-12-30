
from core.answer_generator import AnswerGenerator


def main():
    generator = AnswerGenerator()

    question = "O que são redes neuronais?"

    search_results = [
        {
            "title": "IBM - Redes neuronais",
            "url": "https://www.ibm.com/",
            "description": (
                "Uma rede neural é um modelo de aprendizado "
                "de máquina que utiliza neurónios artificiais "
                "organizados em camadas. Estes neurónios "
                "aprendem padrões através de pesos e parâmetros."
            )
        },
        {
            "title": "Databricks - Redes neuronais",
            "url": "https://www.databricks.com/",
            "description": (
                "As redes neuronais são modelos computacionais "
                "inspirados na estrutura do cérebro humano. "
                "São constituídas por unidades de processamento "
                "interligadas que trabalham em conjunto."
            )
        }
    ]

    result = generator.generate(
        question,
        search_results
    )

    print("=" * 45)
    print("       NEURA - ANSWER GENERATOR")
    print("=" * 45)

    print("\nPergunta:")
    print(question)

    print("\nResposta da NEURA:")
    print(result["answer"])

    print("\nFontes:")

    for source in result["sources"]:
        print(f"- {source['title']}")
        print(f"  {source['url']}")


if __name__ == "__main__":
    main()
