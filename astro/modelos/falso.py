"""MODELO FALSO: resposta fixa, sem IA. Serve para testar tudo sem custo e sem internet."""
from astro.formatos import Resposta


class ModeloFalso:
    nuvem = False

    def __init__(self, respostas=None, nome="sem_ia", limite=8000):
        self.nome, self.limite = nome, limite
        self._respostas = list(respostas or [])
        self.pacotes = []          # os testes olham aqui o que o modelo recebeu

    def responder(self, pacote):
        self.pacotes.append(pacote)
        if self._respostas:
            r = self._respostas.pop(0)
            return r if isinstance(r, Resposta) else Resposta(texto=r)
        return Resposta(texto="Estou sem IA ligada, então só entendo os comandos prontos: hora, clima, "
                              "tarefas, notícias e lembretes. Escolha uma IA no orquestrador para conversar.")

    def testar(self):
        return "Modo sem IA: só os comandos prontos funcionam."
