"""COFRE: a pasta de notas .md que você abre no Obsidian.

O Astro cria notas e acrescenta texto. Reescrever e apagar só acontecem depois
da sua confirmação, e a versão antiga vai para a pasta .lixeira.
"""
import os
import re
from datetime import datetime
from pathlib import Path

PASTAS = ("Fatos", "Projetos", "Diario")
PERFIL = """# Perfil

Escreva aqui o que o Astro deve sempre saber sobre você: como gosta das respostas,
o que estuda, em que trabalha. Ele lê esta nota em toda conversa.
"""


def listar_notas(pasta):
    """Caminhos de todas as notas, menos as da lixeira e das pastas ocultas do Obsidian."""
    pasta = Path(pasta)
    return sorted(p.relative_to(pasta).as_posix() for p in pasta.rglob("*.md")
                  if not any(parte.startswith(".") for parte in p.relative_to(pasta).parts))


def ler_nota(arquivo):
    return Path(arquivo).read_text(encoding="utf-8", errors="replace")


def nome_seguro(titulo):
    nome = re.sub(r'[<>:"/\\|?*#^\[\]\x00-\x1f]', " ", titulo)
    return re.sub(r"\s+", " ", nome).strip(" .")[:80] or "Sem título"


def _gravar(arquivo, texto):
    """Grava em um arquivo ao lado e troca no fim: se faltar luz, a nota antiga continua inteira."""
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    temporario = arquivo.with_name(arquivo.name + ".tmp")
    temporario.write_text(texto, encoding="utf-8", newline="\n")
    os.replace(temporario, arquivo)


def _acrescentar(arquivo, texto):
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    antes = ler_nota(arquivo) if arquivo.exists() else ""
    separador = "" if not antes or antes.endswith("\n") else "\n"
    with arquivo.open("a", encoding="utf-8", newline="\n") as f:
        f.write(separador + texto.rstrip("\n") + "\n")


class Cofre:
    def __init__(self, pasta, caminho):
        """`caminho(base, relativo)` vem da guarda e barra tudo que sair do cofre."""
        self.pasta = Path(pasta)
        self._caminho = caminho
        for nome in PASTAS:
            (self.pasta / nome).mkdir(parents=True, exist_ok=True)
        if not (self.pasta / "Perfil.md").exists():
            _gravar(self.pasta / "Perfil.md", PERFIL)

    def _nota(self, relativo):
        relativo = str(relativo).strip()
        if not relativo.lower().endswith(".md"):
            relativo += ".md"
        return self._caminho(self.pasta, relativo)

    # ---------- notas ----------
    def notas(self):
        validas = []
        for n in listar_notas(self.pasta):
            try:
                self._nota(n)          # um atalho para fora do cofre é ignorado
                validas.append(n)
            except Exception:
                continue
        return validas

    def ler(self, relativo):
        return ler_nota(self._nota(relativo))

    def existe(self, relativo):
        return self._nota(relativo).is_file()

    def criar(self, titulo, texto, pasta="Fatos"):
        """Cria a nota. Se já existir, acrescenta no fim, sem apagar nada."""
        pasta = pasta if pasta in PASTAS else "Fatos"
        relativo = f"{pasta}/{nome_seguro(titulo)}.md"
        arquivo = self._nota(relativo)
        if arquivo.exists():
            _acrescentar(arquivo, "\n" + texto)
        else:
            _gravar(arquivo, f"# {titulo.strip()}\n\n{texto.strip()}\n")
        return relativo

    def reescrever(self, relativo, texto):
        self._para_lixeira(relativo, mover=False)
        _gravar(self._nota(relativo), texto.strip() + "\n")

    def apagar(self, relativo):
        self._para_lixeira(relativo, mover=True)

    def _para_lixeira(self, relativo, mover):
        arquivo = self._nota(relativo)
        destino = self.pasta / ".lixeira" / f"{datetime.now():%Y%m%d-%H%M%S-%f} {arquivo.name}"
        destino.parent.mkdir(exist_ok=True)
        if mover:
            os.replace(arquivo, destino)
        else:
            destino.write_bytes(arquivo.read_bytes())

    # ---------- perfil, fatos e diário ----------
    def perfil(self):
        texto = self.ler("Perfil") if self.existe("Perfil") else ""
        return "" if texto.strip() == PERFIL.strip() else texto

    def fatos(self):
        return self.ler("Fatos/Fatos") if self.existe("Fatos/Fatos") else ""

    def lembrar(self, fato):
        linha = "- " + " ".join(fato.split())
        if linha.lower() in self.fatos().lower().splitlines():
            return False
        if not self.fatos():
            _gravar(self._nota("Fatos/Fatos"), "# Fatos\n\n")
        _acrescentar(self._nota("Fatos/Fatos"), linha)
        return True

    def diario(self, texto, conversa):
        """Uma linha por acontecimento. O final %%c12%% fica invisível no Obsidian e diz de qual conversa veio."""
        hoje = datetime.now()
        nota = self._nota(f"Diario/{hoje:%Y-%m-%d}")
        if not nota.exists():
            _gravar(nota, f"# {hoje:%d/%m/%Y}\n\n")
        _acrescentar(nota, f"- {hoje:%H:%M} {' '.join(texto.split())} %%c{conversa}%%")

    def esquecer_conversa(self, conversa):
        """Tira do diário só as linhas da conversa apagada."""
        for n in self.notas():
            if n.startswith("Diario/"):
                linhas = self.ler(n).splitlines()
                ficam = [x for x in linhas if not x.endswith(f"%%c{conversa}%%")]
                if len(ficam) != len(linhas):
                    _gravar(self._nota(n), "\n".join(ficam) + "\n")

    # ---------- tarefas (caixinhas do Obsidian, em Tarefas.md) ----------
    def tarefas(self):
        if not self.existe("Tarefas"):
            return []
        return [m[1].strip() for m in re.finditer(r"^\s*[-*] \[ \] (.+)$", self.ler("Tarefas"), re.MULTILINE)]

    def adicionar_tarefa(self, texto):
        if not self.existe("Tarefas"):
            _gravar(self._nota("Tarefas"), "# Tarefas\n\n")
        _acrescentar(self._nota("Tarefas"), "- [ ] " + " ".join(texto.split()))

    def concluir_tarefa(self, trecho):
        """Marca a primeira tarefa aberta que contém o trecho. Devolve o texto dela, ou None."""
        trecho = trecho.strip().lower()
        if not trecho or not self.existe("Tarefas"):
            return None
        linhas = self.ler("Tarefas").split("\n")
        for i, linha in enumerate(linhas):
            m = re.match(r"^(\s*[-*] )\[ \] (.+)$", linha)
            if m and trecho in m[2].lower():
                linhas[i] = f"{m[1]}[x] {m[2]}"
                _gravar(self._nota("Tarefas"), "\n".join(linhas))
                return m[2].strip()
        return None
