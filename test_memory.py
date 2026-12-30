
from core.memory import Memory


def main():

    print("================================")
    print("       NEURA - MEMORY TEST")
    print("================================")

    memory = Memory()

    # Guardar informações
    print("\n[1] A guardar memórias...")

    memory.save_memory(
        "conhecimento",
        "O NEURA está a ser desenvolvido em Python."
    )

    memory.save_memory(
        "projeto",
        "O objetivo é criar uma inteligência artificial de raiz."
    )

    memory.save_memory(
        "programacao",
        "O NEURA utiliza redes neuronais desenvolvidas de raiz."
    )

    print("Memórias guardadas com sucesso!")

    # Consultar informações
    print("\n[2] A consultar memória...")

    memories = memory.get_memories()

    for memory_id, category, content in memories:

        print(f"\nID: {memory_id}")
        print(f"Categoria: {category}")
        print(f"Informação: {content}")

    memory.close()

    print("\n================================")
    print("       TESTE CONCLUIDO")
    print("================================")


if __name__ == "__main__":
    main()
