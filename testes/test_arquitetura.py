"""A regra 1 em forma de teste: só o núcleo conhece as outras peças."""
import ast
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent / "astro"
PECAS = ("seguranca", "memoria", "modelos", "ferramentas", "voz")


def importados(arquivo):
    for no in ast.walk(ast.parse(arquivo.read_text(encoding="utf-8"))):
        if isinstance(no, ast.Import):
            yield from (a.name for a in no.names)
        elif isinstance(no, ast.ImportFrom):
            yield no.module or ""


def test_pecas_nao_se_conhecem():
    for peca in PECAS:
        for arquivo in (RAIZ / peca).glob("*.py"):
            for nome in importados(arquivo):
                if nome.startswith("astro."):
                    assert nome.split(".")[1] in (peca, "formatos"), f"{arquivo.name} importa {nome}"


def test_nucleo_nao_conhece_a_tela():
    for arquivo in (RAIZ / "nucleo").glob("*.py"):
        assert not any(n.startswith(("astro.interface", "PySide6")) for n in importados(arquivo))


def test_nada_executa_comandos_do_sistema():
    for arquivo in RAIZ.rglob("*.py"):
        texto = arquivo.read_text(encoding="utf-8")
        assert not {"subprocess", "ctypes", "winreg"} & {n.split(".")[0] for n in importados(arquivo)}, arquivo
        assert "os.system" not in texto and "startfile" not in texto and "os.popen" not in texto, arquivo
