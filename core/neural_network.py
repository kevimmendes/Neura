
# ==================================================
# NEURA - Neural Network
# Primeiro neurónio artificial
# Python 3.12
# ==================================================

class Neuron:

    def __init__(self, learning_rate=0.1):
        # Pesos das entradas
        self.weights = [0.0, 0.0]

        # Valor de ajuste
        self.bias = 0.0

        # Velocidade de aprendizagem
        self.learning_rate = learning_rate

    def predict(self, inputs):
        # Calcular a soma ponderada
        total = sum(
            weight * value
            for weight, value in zip(self.weights, inputs)
        ) + self.bias

        # Função de ativação
        return 1 if total > 0 else 0

    def train(self, inputs, expected):
        # Fazer uma previsão
        prediction = self.predict(inputs)

        # Calcular o erro
        error = expected - prediction

        # Ajustar os pesos
        for i in range(len(self.weights)):
            self.weights[i] += (
                self.learning_rate * error * inputs[i]
            )

        # Ajustar o bias
        self.bias += self.learning_rate * error

        return error


# ==================================================
# TREINO DO NEURÓNIO
# ==================================================

neuron = Neuron()

training_data = [
    ([0, 0], 0),
    ([0, 1], 0),
    ([1, 0], 0),
    ([1, 1], 1)
]

print("NEURA - A iniciar treino neuronal...")

for epoch in range(1000):

    errors = 0

    for inputs, expected in training_data:
        error = neuron.train(inputs, expected)

        if error != 0:
            errors += 1

    print(f"Época {epoch + 1} | Erros: {errors}")

    if errors == 0:
        print("Aprendizagem concluída!")
        break


# ==================================================
# TESTE
# ==================================================

print("\nNEURA - Resultados finais")

for inputs, expected in training_data:
    result = neuron.predict(inputs)

    print(
        f"Entrada: {inputs} | "
        f"Previsão: {result} | "
        f"Esperado: {expected}"
    )

print("\nPesos aprendidos:", neuron.weights)
print("Bias aprendido:", neuron.bias)
