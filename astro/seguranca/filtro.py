"""FILTRO: troca CPF, cartão e senha por um aviso antes de salvar ou enviar.

Ele reduz o risco, mas não pega tudo. O melhor é não ditar esses dados.
"""
import re

_CPF = re.compile(r"(?<!\d)\d{3}[.\s]?\d{3}[.\s]?\d{3}[-\s]?\d{2}(?!\d)")
_CARTAO = re.compile(r"(?<!\d)\d(?:[ -]?\d){12,18}(?!\d)")
_CHAVE = re.compile(r"\b(?:sk-[\w-]{16,}|gh[pousr]_\w{20,}|AKIA[0-9A-Z]{16})")
# "minha senha é X", "senha: X", "a senha do banco é X"
_SENHA = re.compile(r"(\b(?:senha|password|pin|cvv)\b(?:\s+(?:d[aeo]s?|no|na)\s+[\w-]+){0,2}"
                    r"\s*(?:é|eh|:|=)\s*)(\S+)", re.IGNORECASE)


def _so_numeros(t):
    return [int(c) for c in t if c.isdigit()]


def cpf_valido(texto):
    n = _so_numeros(texto)
    if len(n) != 11 or len(set(n)) == 1:
        return False
    for tam in (9, 10):
        soma = sum(v * (tam + 1 - i) for i, v in enumerate(n[:tam]))
        if soma * 10 % 11 % 10 != n[tam]:
            return False
    return True


def cartao_valido(texto):
    """Conta de Luhn, usada por todos os cartões."""
    n = _so_numeros(texto)
    soma = 0
    for i, v in enumerate(reversed(n)):
        v = v * 2 if i % 2 else v
        soma += v - 9 if v > 9 else v
    return 13 <= len(n) <= 19 and len(set(n)) > 1 and soma % 10 == 0


def limpar(texto):
    texto = _CHAVE.sub("[chave oculta]", texto)
    texto = _SENHA.sub(r"\1[senha oculta]", texto)
    texto = _CARTAO.sub(lambda m: "[cartão oculto]" if cartao_valido(m[0]) else m[0], texto)
    return _CPF.sub(lambda m: "[CPF oculto]" if cpf_valido(m[0]) else m[0], texto)
