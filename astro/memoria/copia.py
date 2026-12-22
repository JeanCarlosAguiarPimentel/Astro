"""CÓPIA: guarda o banco, as notas e os ajustes em um .zip, e sabe restaurar."""
import shutil
import sqlite3
import tempfile
import zipfile
from datetime import datetime
from pathlib import Path, PurePosixPath


def criar(pasta_dados):
    pasta = Path(pasta_dados)
    destino = pasta / "copias" / f"astro-{datetime.now():%Y%m%d-%H%M%S-%f}.zip"
    destino.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=pasta) as tmp:
        foto = Path(tmp) / "astro.db"
        if (pasta / "astro.db").exists():
            # Cópia feita pelo próprio SQLite: sai inteira mesmo com o Astro aberto.
            origem, copia = sqlite3.connect(pasta / "astro.db"), sqlite3.connect(foto)
            try:
                origem.backup(copia)
            finally:
                origem.close()
                copia.close()
        with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED) as z:
            if foto.exists():
                z.write(foto, "astro.db")
            if (pasta / "config.json").exists():
                z.write(pasta / "config.json", "config.json")
            for p in (pasta / "cofre").rglob("*"):
                if p.is_file() and not p.is_symlink():
                    z.write(p, p.relative_to(pasta).as_posix())
    return destino


def restaurar(pasta_dados, arquivo):
    """Volta para a cópia. Antes, guarda o estado atual em outra cópia, que é devolvida."""
    pasta = Path(pasta_dados)
    with tempfile.TemporaryDirectory(dir=pasta) as tmp, zipfile.ZipFile(arquivo) as z:
        for nome in z.namelist():
            p = PurePosixPath(nome.replace("\\", "/"))
            if (p.is_absolute() or ".." in p.parts or ":" in nome
                    or p.parts[0] not in ("astro.db", "config.json", "cofre")):
                raise ValueError("Esse .zip não é uma cópia do Astro.")
        if "astro.db" not in z.namelist():
            raise ValueError("Esse .zip não é uma cópia do Astro.")
        z.extractall(tmp)
        antes = criar(pasta)
        for nome in ("astro.db", "config.json", "cofre"):
            novo, atual = Path(tmp) / nome, pasta / nome
            if atual.is_dir():
                shutil.rmtree(atual)
            else:
                atual.unlink(missing_ok=True)
            if novo.exists():
                shutil.move(novo, atual)
    return antes
