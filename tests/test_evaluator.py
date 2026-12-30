
import sys
import tempfile
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_DIR))

from core.learning import Learning
from core.evaluator import Evaluator


def main():

    print("=" * 45)
    print("       NEURA - TESTE DO AVALIADOR")
    print("=" * 45)

    temp = tempfile.TemporaryDirectory()
    database_path = Path(temp.name) / "test.db"

    learning = Learning(database_path)
    evaluator = Evaluator(learning)

    try:

        print("\n[1] CORRESPONDÊNCIA DIRETA")

        result = evaluator.evaluate_answer(
            "Uma rede neural é um modelo computacional "
            "inspirado nos neurónios.",
            [
                "modelo computacional",
                "neurónios"
            ]
        )

        print(result)

        print("\n[2] CORRESPONDÊNCIA SEMÂNTICA")

        result = evaluator.evaluate_answer(
            "A rede neural consegue identificar padrões.",
            [
                "reconhecer padrões"
            ]
        )

        print(result)

        print("\n[3] CONCEITOS EM FALTA")

        result = evaluator.evaluate_answer(
            "Uma rede neural possui uma camada de entrada "
            "e uma camada de saída.",
            [
                "camada de entrada",
                "camadas ocultas",
                "camada de saída"
            ]
        )

        print(result)

        print("\n[4] REGISTAR AVALIAÇÃO")

        learning.record_evaluation(
            "teste_semantica",
            result["score"],
            "Teste de correspondência semântica"
        )

        print(
            "Histórico:",
            learning.get_evaluation_history()
        )

        print("\n[5] ESTATÍSTICAS")

        print(learning.get_statistics())

        print("\n================================")
        print("       TESTES CONCLUÍDOS")
        print("================================")

    finally:

        learning.close()
        temp.cleanup()


if __name__ == "__main__":
    main()
