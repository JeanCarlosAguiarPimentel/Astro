"""TERMINAL: conversa por texto. Funciona sem tela, sem microfone e sem PySide6."""
import copy

from astro.memoria import copia
from astro.nucleo.configuracao import IAS

AJUDA = """Escreva o que quiser, ou use:
  /ia          mostra as IAs; /ia e o nome troca, sem perder a memória
  /nova        começa outra conversa
  /conversas   lista as conversas guardadas
  /acoes       mostra o que foi pedido, permitido e negado
  /copia       cria uma cópia de segurança
  /sair        fecha"""


def _confirmar(pergunta):
    return input(f"\n{pergunta} (sim/não) ").strip().lower() in ("s", "sim")


def rodar(orq):
    orq.confirmar = _confirmar
    print(f"{orq.cfg['geral']['nome_do_astro']} pronto. Escreva /ajuda para ver os comandos.")
    while True:
        try:
            frase = input("\nvocê > ").strip()
            if frase in ("/sair", "/exit"):
                return
            if frase.startswith("/"):
                _comando(orq, frase)
            else:
                for passo in orq.atender(frase):
                    if passo.texto:
                        print("astro >", passo.texto)
        except (EOFError, KeyboardInterrupt):
            print()
            return


def _comando(orq, frase):
    nome, _, valor = frase.partition(" ")
    if nome == "/ia" and valor not in IAS:
        for codigo, (titulo, explicacao) in IAS.items():
            print(f"  {'*' if codigo == orq.cfg['modelo']['em_uso'] else ' '} {codigo:18} {titulo}. {explicacao}")
        print("Para trocar: /ia claude-sonnet-5-6")
    elif nome == "/ia":
        novo = copy.deepcopy(orq.cfg)
        novo["modelo"]["em_uso"] = valor
        print(f"Agora uso: {IAS[valor][0]}. A memória continua a mesma." if orq.aplicar(novo) else "Nada mudou.")
    elif nome == "/nova":
        orq.conversa = orq.banco.nova_conversa()
        print("Conversa nova.")
    elif nome == "/conversas":
        for numero, titulo, inicio, quantas in orq.banco.conversas():
            print(f"  {numero}  {inicio[:16].replace('T', ' ')}  {titulo}  ({quantas} mensagens)")
    elif nome == "/acoes":
        for data, ferramenta, argumentos, decisao, _ in orq.banco.acoes(30):
            print(f"  {data[:16].replace('T', ' ')}  {ferramenta}  {argumentos}  -> {decisao}")
    elif nome == "/copia":
        print("Cópia criada em", copia.criar(orq.pasta))
    else:
        print(AJUDA)
