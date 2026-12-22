"""GUARDA: toda ação passa por aqui. O que não está na lista é negado."""
import re
from pathlib import Path

from astro.formatos import AcaoNegada

PERMITIDA, CONFIRMAR, NEGADA = "permitida", "confirmar", "negada"

REGRAS = {
    "ver_hora": PERMITIDA,
    "ver_clima": PERMITIDA,
    "ver_noticias": PERMITIDA,
    "listar_tarefas": PERMITIDA,
    "adicionar_tarefa": PERMITIDA,
    "concluir_tarefa": PERMITIDA,
    "buscar_notas": PERMITIDA,
    "criar_nota": PERMITIDA,
    "lembrar": PERMITIDA,
    "reescrever_nota": CONFIRMAR,
    "apagar_nota": CONFIRMAR,
    "apagar_conversa": CONFIRMAR,
    "ativar_nuvem": CONFIRMAR,
    # Escritas aqui só para deixar claro. Qualquer nome fora da lista também é negado.
    "executar_comando": NEGADA,
    "abrir_programa": NEGADA,
    "controlar_musica": NEGADA,
    "ler_senhas": NEGADA,
}

# Nomes que o Windows reserva para dispositivos; não podem virar arquivo.
_RESERVADOS = re.compile(r"^(con|prn|aux|nul|com\d|lpt\d)(\..*)?$", re.IGNORECASE)


class Guarda:
    def __init__(self, pasta_dados, desligadas=lambda: ()):
        self.pasta = Path(pasta_dados).resolve()
        self._desligadas = desligadas

    def decidir(self, acao):
        regra = REGRAS.get(acao, NEGADA)
        return NEGADA if acao in self._desligadas() else regra

    def caminho(self, base, relativo):
        """Devolve o caminho completo, ou nega se ele sair de `base` (que fica em AstroDados)."""
        base = Path(base).resolve()
        if not base.is_relative_to(self.pasta):
            raise AcaoNegada("Essa pasta fica fora de AstroDados.")
        texto = str(relativo).replace("\\", "/")
        partes = texto.split("/")
        # ":" cobre "C:" e os fluxos ocultos do Windows ("nota.md:segredo").
        if (texto.startswith("/") or "\0" in texto or ":" in texto or ".." in partes
                or any(_RESERVADOS.match(p) for p in partes)):
            raise AcaoNegada("Esse caminho não é permitido.")
        # resolve() segue atalhos, então um atalho para fora também é barrado.
        final = (base / texto).resolve()
        if not final.is_relative_to(base):
            raise AcaoNegada("Esse caminho sai da pasta permitida.")
        return final
