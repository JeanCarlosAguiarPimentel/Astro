"""Liga as peças e inicia o Astro.

  python main.py                     barra no topo da tela
  python main.py --terminal          conversa por texto
  python main.py --instalar-voz      baixa os modelos de voz (uma vez só)
  python main.py --copia             cria uma cópia de segurança
  python main.py --restaurar X.zip   volta para uma cópia
"""
import argparse
import logging
import sys
from logging.handlers import RotatingFileHandler

from astro.nucleo.configuracao import VOZES, Configuracao, pasta_dados


def main():
    p = argparse.ArgumentParser(description="Astro, seu assistente pessoal")
    p.add_argument("--terminal", action="store_true", help="conversa por texto, sem a barra")
    p.add_argument("--instalar-voz", action="store_true", help="baixa os modelos de voz")
    p.add_argument("--copia", action="store_true", help="cria uma cópia de segurança")
    p.add_argument("--restaurar", metavar="ARQUIVO", help="volta para uma cópia de segurança")
    op = p.parse_args()
    pasta = pasta_dados()
    # O registro guarda só erros do programa, nunca o que você fala.
    logging.basicConfig(level=logging.WARNING, format="%(asctime)s %(levelname)s %(message)s", handlers=[
        RotatingFileHandler(pasta / "erros.log", maxBytes=500_000, backupCount=1, encoding="utf-8")])

    if op.instalar_voz:
        from astro.voz.instalar import instalar
        return instalar(pasta / "modelos_voz", Configuracao(pasta).dados["voz"]["ouvido"], VOZES)
    if op.copia:
        from astro.memoria import copia
        return print("Cópia criada em", copia.criar(pasta))
    if op.restaurar:
        return restaurar(pasta, op.restaurar)

    from astro.nucleo.orquestrador import Orquestrador
    if not op.terminal:
        try:
            from astro.interface.app import rodar
        except ImportError as erro:
            print(f"Não consegui abrir a barra ({erro}). Vou usar o terminal.")
            op.terminal = True
    if op.terminal:
        from astro.interface.terminal import rodar
    orq = Orquestrador(pasta)
    try:
        return rodar(orq)
    finally:
        orq.fechar()


def restaurar(pasta, arquivo):
    from zipfile import BadZipFile

    from astro.memoria import copia
    print("Feche o Astro antes de continuar.")
    if input("Trocar o histórico, as notas e os ajustes atuais pelos da cópia? (sim/não) ").strip().lower() != "sim":
        return print("Nada mudou.")
    try:
        antes = copia.restaurar(pasta, arquivo)
    except (OSError, ValueError, BadZipFile) as erro:
        sys.exit(f"Não consegui restaurar: {erro}")
    print("Pronto. O estado anterior ficou guardado em", antes)


if __name__ == "__main__":
    sys.exit(main())
