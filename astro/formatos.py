"""FORMATOS: os "envelopes" que as peças trocam entre si.

As peças (memória, modelos, voz, ferramentas) não se conhecem. Elas só conhecem
estes formatos, e é por isso que dá para trocar uma sem mexer nas outras.
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Callable


def agora():
    return datetime.now().isoformat(timespec="seconds")


@dataclass(frozen=True)
class Mensagem:
    """Uma fala da conversa. É igual para qualquer modelo."""
    autor: str                 # "usuario", "astro" ou "aviso" (erro mostrado na tela)
    texto: str
    data: str = field(default_factory=agora)
    modelo: str = ""           # quem respondeu (vazio nas falas do usuário)


@dataclass
class Pedido:
    """Ação que o modelo PEDE. Quem decide se ela acontece é a guarda."""
    nome: str
    argumentos: dict
    id: str = ""


@dataclass
class Resposta:
    texto: str = ""
    pedidos: list[Pedido] = field(default_factory=list)
    bruto: Any = None          # formato original do modelo; só o adaptador dele usa


@dataclass
class Pacote:
    """Tudo que um modelo recebe para responder. O modelo não guarda nada."""
    sistema: str
    mensagens: list[Mensagem]
    ferramentas: list["Ferramenta"] = field(default_factory=list)
    # Ações já feitas nesta pergunta: (resposta que pediu, resultados na mesma ordem)
    passos: list[tuple[Resposta, list[str]]] = field(default_factory=list)


@dataclass
class Passo:
    """Algo para mostrar e falar. Uma resposta pode ter vários passos."""
    texto: str = ""
    cartao: tuple[str, dict] | None = None
    grupo: str = ""            # permite pular um grupo inteiro, como as notícias
    modelo: str = ""           # qual modelo escreveu o texto (vazio nos comandos prontos)


@dataclass
class Resultado:
    """O que uma ferramenta devolve."""
    texto: str
    cartao: tuple[str, dict] | None = None
    passos: list[Passo] = field(default_factory=list)


@dataclass
class Ferramenta:
    nome: str
    descricao: str
    funcao: Callable[..., Resultado]
    parametros: dict[str, str] = field(default_factory=dict)   # nome -> explicação
    opcionais: tuple[str, ...] = ()
    espera: tuple[str, dict] | None = None                     # cartão enquanto trabalha

    def esquema(self):
        return {"type": "object",
                "properties": {n: {"type": "string", "description": d} for n, d in self.parametros.items()},
                "required": [n for n in self.parametros if n not in self.opcionais],
                "additionalProperties": False}


class ErroDoModelo(Exception):
    """Falha com um texto que já pode ser mostrado à pessoa."""


class AcaoNegada(Exception):
    """A guarda não deixou."""
