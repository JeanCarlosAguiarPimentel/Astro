"""FERRAMENTAS: o que o Astro sabe fazer.

Elas não acessam nada por conta própria: recebem prontas a função que baixa sites
permitidos, o cofre e a busca. O texto `descricao` é o que o modelo lê para saber
quando pedir cada uma.
"""
from astro.ferramentas import clima, hora, noticias, notas, tarefas


def criar(baixar, cofre, busca, cidade, limpar):
    lista = [*hora.criar(), *clima.criar(baixar, cidade), *noticias.criar(baixar),
             *tarefas.criar(cofre, limpar), *notas.criar(cofre, busca, limpar)]
    return {f.nome: f for f in lista}
