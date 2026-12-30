
import math
import random


class NeuralNetwork:

    def __init__(self, input_size, hidden_size, output_size):

        self.learning_rate = 0.5

        # Pesos: entrada -> camada oculta
        self.weights_input_hidden = [
            [random.uniform(-1, 1) for _ in range(input_size)]
            for _ in range(hidden_size)
        ]

        # Pesos: camada oculta -> saída
        self.weights_hidden_output = [
            [random.uniform(-1, 1) for _ in range(hidden_size)]
            for _ in range(output_size)
        ]

        self.bias_hidden = [0.0] * hidden_size
        self.bias_output = [0.0] * output_size

    def sigmoid(self, x):
        x = max(-500, min(500, x))
        return 1 / (1 + math.exp(-x))

    def sigmoid_derivative(self, value):
        return value * (1 - value)

    def predict(self, inputs):

        self.hidden = []

        # Camada oculta
        for i, weights in enumerate(self.weights_input_hidden):

            total = sum(
                w * x for w, x in zip(weights, inputs)
            ) + self.bias_hidden[i]

            self.hidden.append(self.sigmoid(total))

        # Camada de saída
        self.output = []

        for i, weights in enumerate(self.weights_hidden_output):

            total = sum(
                w * x for w, x in zip(weights, self.hidden)
            ) + self.bias_output[i]

            self.output.append(self.sigmoid(total))

        return self.output

    def train(self, inputs, targets):

        outputs = self.predict(inputs)

        # Erro da camada de saída
        output_errors = [
            target - output
            for target, output in zip(targets, outputs)
        ]

        output_deltas = [
            error * self.sigmoid_derivative(output)
            for error, output in zip(output_errors, outputs)
        ]

        # Erro da camada oculta
        hidden_deltas = []

        for h in range(len(self.hidden)):

            error = sum(
                self.weights_hidden_output[o][h] * output_deltas[o]
                for o in range(len(output_deltas))
            )

            hidden_deltas.append(
                error * self.sigmoid_derivative(self.hidden[h])
            )

        # Atualizar pesos da saída
        for o in range(len(self.weights_hidden_output)):

            for h in range(len(self.hidden)):
                self.weights_hidden_output[o][h] += (
                    self.learning_rate
                    * output_deltas[o]
                    * self.hidden[h]
                )

            self.bias_output[o] += (
                self.learning_rate * output_deltas[o]
            )

        # Atualizar pesos da entrada
        for h in range(len(self.weights_input_hidden)):

            for i in range(len(inputs)):
                self.weights_input_hidden[h][i] += (
                    self.learning_rate
                    * hidden_deltas[h]
                    * inputs[i]
                )

            self.bias_hidden[h] += (
                self.learning_rate * hidden_deltas[h]
            )


# ==========================================
# TESTE DA REDE NEURONAL
# ==========================================

network = NeuralNetwork(
    input_size=2,
    hidden_size=4,
    output_size=1
)

training_data = [
    ([0, 0], [0]),
    ([0, 1], [1]),
    ([1, 0], [1]),
    ([1, 1], [0])
]

print("NEURA - Treino da rede neuronal")

for epoch in range(10000):

    random.shuffle(training_data)

    for inputs, targets in training_data:
        network.train(inputs, targets)

print("\nResultados finais:")

for inputs, targets in training_data:

    result = network.predict(inputs)

    print(
        f"Entrada: {inputs} | "
        f"Resultado: {result[0]:.4f} | "
        f"Esperado: {targets[0]}"
    )

print("\nTreino concluído!")
