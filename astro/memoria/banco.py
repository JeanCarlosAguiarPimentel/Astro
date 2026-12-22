"""BANCO: o histórico exato, em astro.db. Cada mensagem e cada decisão da guarda."""
import json
import sqlite3
import threading

from astro.formatos import Mensagem, agora

_TABELAS = """
CREATE TABLE IF NOT EXISTS conversas(
    id INTEGER PRIMARY KEY, titulo TEXT NOT NULL, inicio TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS mensagens(
    id INTEGER PRIMARY KEY, conversa_id INTEGER NOT NULL REFERENCES conversas(id) ON DELETE CASCADE,
    autor TEXT NOT NULL, texto TEXT NOT NULL, data TEXT NOT NULL, modelo TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS acoes(
    id INTEGER PRIMARY KEY, conversa_id INTEGER REFERENCES conversas(id) ON DELETE CASCADE,
    data TEXT NOT NULL, ferramenta TEXT NOT NULL, argumentos TEXT NOT NULL,
    decisao TEXT NOT NULL, resultado TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS resumos(
    id INTEGER PRIMARY KEY, conversa_id INTEGER NOT NULL REFERENCES conversas(id) ON DELETE CASCADE,
    ate_mensagem INTEGER NOT NULL, texto TEXT NOT NULL, data TEXT NOT NULL, modelo TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS mensagens_por_conversa ON mensagens(conversa_id, id);
"""


class Banco:
    def __init__(self, arquivo):
        # A tela e o trabalho usam linhas de execução diferentes: a trava evita conflito.
        self._trava = threading.RLock()
        self._con = sqlite3.connect(arquivo, check_same_thread=False, timeout=10)
        self._con.execute("PRAGMA foreign_keys=ON")
        self._con.execute("PRAGMA secure_delete=ON")   # apagar é apagar mesmo
        self._con.executescript(_TABELAS)

    def _rodar(self, sql, valores=()):
        with self._trava, self._con:
            return self._con.execute(sql, valores)

    def _ler(self, sql, valores=()):
        with self._trava:
            return self._con.execute(sql, valores).fetchall()

    def fechar(self):
        with self._trava:
            self._con.close()

    # ---------- conversas ----------
    def nova_conversa(self):
        return self._rodar("INSERT INTO conversas(titulo, inicio) VALUES('Nova conversa', ?)",
                           (agora(),)).lastrowid

    def ultima_conversa(self):
        """Continua de onde parou. É assim que o Astro lembra do que foi dito ontem."""
        achou = self._ler("SELECT id FROM conversas ORDER BY id DESC LIMIT 1")
        return achou[0][0] if achou else self.nova_conversa()

    def conversas(self):
        return self._ler("""SELECT c.id, c.titulo, c.inicio, COUNT(m.id) FROM conversas c
                            LEFT JOIN mensagens m ON m.conversa_id = c.id
                            GROUP BY c.id ORDER BY c.id DESC""")

    def apagar_conversa(self, conversa):
        self._rodar("DELETE FROM conversas WHERE id = ?", (conversa,))

    # ---------- mensagens ----------
    def salvar(self, conversa, m):
        with self._trava:
            novo = self._rodar("INSERT INTO mensagens(conversa_id, autor, texto, data, modelo) VALUES(?,?,?,?,?)",
                               (conversa, m.autor, m.texto, m.data, m.modelo)).lastrowid
            self._rodar("UPDATE conversas SET titulo = ? WHERE id = ? AND titulo = 'Nova conversa'",
                        (m.texto[:60], conversa))
        return novo

    def mensagens(self, conversa, depois_de=0):
        """Lista de (id, Mensagem), da mais antiga para a mais nova."""
        return [(i, Mensagem(*resto)) for i, *resto in self._ler(
            "SELECT id, autor, texto, data, modelo FROM mensagens WHERE conversa_id = ? AND id > ? ORDER BY id",
            (conversa, depois_de))]

    def procurar(self, trecho, limite=50):
        trecho = trecho.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        return self._ler("""SELECT data, autor, texto, conversa_id FROM mensagens
                            WHERE texto LIKE ? ESCAPE '\\' ORDER BY id DESC LIMIT ?""", (f"%{trecho}%", limite))

    # ---------- resumos ----------
    def resumo(self, conversa):
        """(id da última mensagem resumida, texto)"""
        achou = self._ler("SELECT ate_mensagem, texto FROM resumos WHERE conversa_id = ? ORDER BY id DESC LIMIT 1",
                          (conversa,))
        return achou[0] if achou else (0, "")

    def salvar_resumo(self, conversa, ate, texto, modelo):
        self._rodar("INSERT INTO resumos(conversa_id, ate_mensagem, texto, data, modelo) VALUES(?,?,?,?,?)",
                    (conversa, ate, texto, agora(), modelo))

    # ---------- ações ----------
    def registrar(self, conversa, ferramenta, argumentos, decisao, resultado):
        self._rodar("""INSERT INTO acoes(conversa_id, data, ferramenta, argumentos, decisao, resultado)
                       VALUES(?,?,?,?,?,?)""",
                    (conversa, agora(), ferramenta, json.dumps(argumentos, ensure_ascii=False),
                     decisao, resultado[:500]))

    def acoes(self, limite=200):
        return self._ler("""SELECT data, ferramenta, argumentos, decisao, resultado FROM acoes
                            ORDER BY id DESC LIMIT ?""", (limite,))
