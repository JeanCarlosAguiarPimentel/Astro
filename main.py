from pathlib import Path


def listar_notas(pasta):
    nomes = []

    for arquivo in pasta.glob("*.md"):
        nomes.append(arquivo.name)

    return nomes


def ler_nota(arquivo):
    return arquivo.read_text(encoding="utf-8")


pasta = Path(__file__).resolve().parent / "laboratorio"

for nome in listar_notas(pasta):
    print("===", nome, "===")
    print(ler_nota(pasta / nome))
