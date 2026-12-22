"""BUSCA: acha notas pelo assunto, ignorando acentos (FTS5 do SQLite)."""
import re
import sqlite3
import threading

_VAZIAS = set("a o e as os um uma de do da dos das em no na nos nas que qual quais quem como quando onde "
              "por para pra com sem se eu ele ela meu minha meus minhas seu sua voce você me mim isso isto "
              "esse essa este esta sobre foi ser é são era tem ter fala falar diga hoje mais".split())


def palavras(pergunta):
    return [p for p in re.findall(r"\w+", pergunta.lower()) if p not in _VAZIAS and len(p) > 1][:12]


class Busca:
    def __init__(self, arquivo, cofre):
        self.cofre = cofre
        self._trava = threading.RLock()
        self._con = sqlite3.connect(arquivo, check_same_thread=False, timeout=10)
        self._con.executescript("""
            CREATE VIRTUAL TABLE IF NOT EXISTS notas USING fts5(
                nome, texto, tokenize="unicode61 remove_diacritics 2");
            CREATE TABLE IF NOT EXISTS notas_lidas(nome TEXT PRIMARY KEY, versao TEXT NOT NULL);""")

    def fechar(self):
        with self._trava:
            self._con.close()

    def atualizar(self):
        """Relê só as notas que mudaram, inclusive as editadas por você no Obsidian."""
        with self._trava, self._con:
            lidas = dict(self._con.execute("SELECT nome, versao FROM notas_lidas"))
            atuais = {}
            for nome in self.cofre.notas():
                try:
                    info = (self.cofre.pasta / nome).stat()
                    atuais[nome] = f"{info.st_mtime_ns}-{info.st_size}"
                    if lidas.get(nome) == atuais[nome]:
                        continue
                    texto = self.cofre.ler(nome)
                except OSError:
                    atuais.pop(nome, None)      # apagada ou presa por outro programa agora
                    continue
                self._con.execute("DELETE FROM notas WHERE nome = ?", (nome,))
                self._con.execute("INSERT INTO notas(nome, texto) VALUES(?, ?)", (nome, texto))
                self._con.execute("INSERT OR REPLACE INTO notas_lidas VALUES(?, ?)", (nome, atuais[nome]))
            for nome in lidas.keys() - atuais.keys():
                self._con.execute("DELETE FROM notas WHERE nome = ?", (nome,))
                self._con.execute("DELETE FROM notas_lidas WHERE nome = ?", (nome,))

    def procurar(self, pergunta, quantas=3, sem_diario=False):
        """Lista de (nome, trecho). As melhores vêm primeiro."""
        termos = palavras(pergunta)
        if not termos:
            return []
        self.atualizar()
        consulta = " OR ".join(f'"{t}"' for t in termos)
        filtro = "AND nome NOT LIKE 'Diario/%'" if sem_diario else ""
        with self._trava:
            return self._con.execute(
                f"""SELECT nome, snippet(notas, 1, '', '', ' … ', 60) FROM notas
                    WHERE notas MATCH ? {filtro} ORDER BY bm25(notas, 3.0, 1.0) LIMIT ?""",
                (consulta, quantas)).fetchall()
