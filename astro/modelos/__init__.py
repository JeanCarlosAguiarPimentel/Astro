"""MODELOS: um adaptador para cada LLM. Todos recebem o mesmo Pacote e devolvem uma Resposta.

Para acrescentar um modelo, crie um arquivo com uma classe que tenha:
  nome, nuvem (True se a conversa sai do PC), limite (tokens que cabem no pacote)
  responder(pacote) -> Resposta
  testar() -> texto que explica se está tudo certo
e registre a classe em astro/nucleo/orquestrador.py, na função criar_modelo.
"""
