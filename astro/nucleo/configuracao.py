"""CONFIGURAÇÃO: os ajustes do painel, em AstroDados/config.json. Nunca guarda chaves."""
import copy
import json
import os
import re
from pathlib import Path

VOZES = {"pt_BR-cadu-medium": "Cadu", "pt_BR-jeff-medium": "Jeff"}
OUVIDOS = ("tiny", "base", "small", "medium")
MODELOS = {"ollama": "Ollama (no seu PC, grátis)", "claude": "Claude (na nuvem, pago)", "sem_ia": "Sem IA"}

PADRAO = {
    "geral": {"nome_do_astro": "Astro", "como_me_chamar": "", "cidade": ""},
    "modelo": {"em_uso": "ollama", "ollama_nome": "qwen3.5:4b", "ollama_contexto": 8192,
               "claude_nome": "claude-opus-5-6", "nuvem_autorizada": False},
    "voz": {"falar": True, "voz": "pt_BR-cadu-medium", "velocidade": 1.0, "volume": 1.0,
            "microfone": "", "ouvido": "small"},
    "ferramentas": {"desligadas": []},
    "visual": {"tema": "escuro", "destaque": "", "tamanho": 1.0, "posicao": "centro"},
}


def _texto(maximo, vazio=True):
    return lambda v: isinstance(v, str) and len(v) <= maximo and (vazio or bool(v.strip()))


def _entre(a, b):
    return lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and a <= v <= b


def _um_de(opcoes):
    return lambda v: isinstance(v, str) and v in opcoes


def _sim_nao(v):
    return isinstance(v, bool)


REGRAS = {
    "geral.nome_do_astro": (_texto(30, vazio=False), "O nome precisa ter de 1 a 30 letras."),
    "geral.como_me_chamar": (_texto(40), "Use até 40 letras."),
    "geral.cidade": (_texto(80), "Use até 80 letras."),
    "modelo.em_uso": (_um_de(MODELOS), "Modelo desconhecido."),
    "modelo.ollama_nome": (lambda v: isinstance(v, str) and re.fullmatch(r"[\w./:-]{1,100}", v)
                           and not re.search(r"[-:]cloud$", v.lower()),
                           "Nome de modelo do Ollama inválido. Os que terminam em 'cloud' rodam na nuvem."),
    "modelo.ollama_contexto": (lambda v: type(v) is int and 4096 <= v <= 131072, "Use de 4096 a 131072."),
    "modelo.claude_nome": (lambda v: isinstance(v, str) and re.fullmatch(r"claude-[\w.-]{1,60}", v),
                           "O nome do modelo começa com 'claude-'."),
    "modelo.nuvem_autorizada": (_sim_nao, "Valor inválido."),
    "voz.falar": (_sim_nao, "Valor inválido."),
    "voz.voz": (_um_de(VOZES), "Voz desconhecida."),
    "voz.velocidade": (_entre(0.5, 2), "A velocidade vai de 0,5 a 2."),
    "voz.volume": (_entre(0, 1), "O volume vai de 0 a 1."),
    "voz.microfone": (_texto(200), "Microfone inválido."),
    "voz.ouvido": (_um_de(OUVIDOS), "Tamanho desconhecido."),
    "ferramentas.desligadas": (lambda v: isinstance(v, list) and all(isinstance(x, str) for x in v),
                               "Lista inválida."),
    "visual.tema": (_um_de(("escuro", "claro")), "Tema desconhecido."),
    "visual.destaque": (lambda v: isinstance(v, str) and re.fullmatch(r"(#[0-9a-fA-F]{6})?", v) is not None,
                        "Use uma cor como #a6ff2e."),
    "visual.tamanho": (_entre(0.8, 1.6), "O tamanho vai de 0,8 a 1,6."),
    "visual.posicao": (_um_de(("esquerda", "centro", "direita")), "Posição desconhecida."),
}


def pasta_dados():
    """AstroDados fica na pasta do usuário, fora do repositório e do OneDrive."""
    pasta = Path(os.environ.get("ASTRO_DADOS") or Path.home() / "AstroDados").expanduser().resolve()
    pasta.mkdir(parents=True, exist_ok=True)
    return pasta


def erros(cfg):
    """Lista de (campo, explicação). Vazia quer dizer que está tudo certo."""
    saida = []
    for campo, (valido, mensagem) in REGRAS.items():
        grupo, nome = campo.split(".")
        if not valido(cfg.get(grupo, {}).get(nome)):
            saida.append((campo, mensagem))
    return saida


def padrao():
    return copy.deepcopy(PADRAO)


class Configuracao:
    def __init__(self, pasta):
        self.arquivo = Path(pasta) / "config.json"
        self.dados = self._ler()

    def _ler(self):
        """Valor que falta ou está errado volta ao padrão; os outros são mantidos."""
        cfg = padrao()
        try:
            lido = json.loads(self.arquivo.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return cfg
        except (OSError, ValueError):
            os.replace(self.arquivo, self.arquivo.with_suffix(".estragado.json"))
            return cfg
        for campo, (valido, _) in REGRAS.items():
            grupo, nome = campo.split(".")
            parte = lido.get(grupo) if isinstance(lido, dict) else None
            if isinstance(parte, dict) and nome in parte and valido(parte[nome]):
                cfg[grupo][nome] = parte[nome]
        return cfg

    def salvar(self, novo):
        achados = erros(novo)
        if achados:
            raise ValueError(achados[0][1])
        limpo = {g: {n: novo[g][n] for n in campos} for g, campos in PADRAO.items()}
        temporario = self.arquivo.with_suffix(".tmp")
        temporario.write_text(json.dumps(limpo, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(temporario, self.arquivo)
        self.dados = copy.deepcopy(limpo)
