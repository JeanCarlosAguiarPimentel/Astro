"""APP: abre a barra e o painel. Uma linha de execução cuida da tela; outra ouve, espera a resposta e fala."""
import logging
import queue
import threading
from contextlib import closing

from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtWidgets import QApplication, QInputDialog, QMenu, QMessageBox

from astro.interface.barra import Barra
from astro.interface.painel import Painel
from astro.interface.tema import Tema


class Trabalho(threading.Thread):
    """Ouve, pede a resposta ao núcleo, mostra e fala. Nunca mexe na tela direto: usa sinais."""

    def __init__(self, orq, barra, ouvido, fala):
        super().__init__(daemon=True)
        self.orq, self.barra, self.ouvido, self.fala = orq, barra, ouvido, fala
        self.pedidos = queue.Queue()           # texto digitado, ou None para ouvir o microfone
        self.cancelado = threading.Event()
        self.pular = threading.Event()
        self.fim = False

    # ---------- chamados pela tela ----------
    def botao(self, nome):
        if nome == "ouvir":
            return self.pedir(None)
        if nome == "fechar":
            self.cancelado.set()
        if nome == "pular":
            self.pular.set()
        self.fala.parar.set()                  # "proxima" só corta a fala atual

    def pedir(self, texto):
        self.cancelado.set()                   # interrompe o que estiver acontecendo
        self.fala.parar.set()
        self.pedidos.put(texto)

    def encerrar(self):
        self.fim = True
        self.pedir("")
        self.join(3)

    # ---------- ciclo ----------
    def run(self):
        while not self.fim:
            self.barra.mostrar_sinal.emit("repouso", {})
            frase = self.pedidos.get()
            self.cancelado.clear()
            self.pular.clear()
            try:
                if frase is None:
                    frase = self.escutar()
                if frase:
                    self.responder(frase)
            except Exception:
                logging.exception("erro ao atender")
                self.avisar("Algo deu errado. O motivo está no arquivo erros.log, na pasta AstroDados.")

    def escutar(self):
        voz = self.orq.cfg["voz"]
        self.barra.mostrar_sinal.emit("pensando", {"texto": "Preparando para ouvir..."})
        try:
            self.ouvido.carregar(voz["ouvido"])
        except Exception:
            logging.exception("modelo de ouvir")
            return self.avisar("A voz ainda não foi instalada. Rode o INSTALAR.bat, ou clique com o "
                               "botão direito na barra para digitar.")
        self.barra.mostrar_sinal.emit("ouvindo", {})
        try:
            audio = self.ouvido.gravar(self.cancelado, voz["microfone"])
        except Exception:
            logging.exception("microfone")
            return self.avisar("Não consegui usar o microfone. Confira a aba Voz do orquestrador, ou clique com o "
                               "botão direito na barra para digitar.")
        if audio is None:
            return ""
        self.barra.mostrar_sinal.emit("pensando", {"texto": "Entendendo..."})
        return self.ouvido.transcrever(audio, self.orq.cfg["geral"]["nome_do_astro"])

    def responder(self, frase):
        with closing(self.orq.atender(frase)) as passos:
            for p in passos:
                if self.cancelado.is_set():
                    break
                if p.grupo == "noticias" and self.pular.is_set():
                    continue
                if p.cartao:
                    self.barra.mostrar_sinal.emit(*p.cartao)
                elif p.texto:
                    self.barra.mostrar_sinal.emit("texto", {
                        "rotulo": self.orq.cfg["geral"]["nome_do_astro"].upper(), "texto": p.texto})
                if p.texto:
                    self.dizer(p.texto)
                elif p.grupo:
                    self.cancelado.wait(2.5)

    def dizer(self, texto):
        voz = self.orq.cfg["voz"]
        self.fala.parar.clear()
        if self.cancelado.is_set():
            return
        if voz["falar"] and self.fala.instalada(voz["voz"]):
            self.barra.falando_sinal.emit(True)
            try:
                self.fala.dizer(texto, voz["voz"], voz["velocidade"], voz["volume"])
                self.cancelado.wait(1.2)
                return
            except Exception:
                logging.exception("fala")
            finally:
                self.barra.falando_sinal.emit(False)
        self.fala.parar.wait(min(25, 2.5 + len(texto) / 16))   # sem voz: dá tempo de ler

    def avisar(self, texto):
        self.barra.mostrar_sinal.emit("erro", {"texto": texto})
        self.dizer(texto)
        return ""


class Confirmador(QObject):
    """Mostra a pergunta na tela e faz quem perguntou esperar. Fechar a janela vale como não."""
    pergunta = Signal(str, object)

    def __init__(self, estilo):
        super().__init__()
        self.estilo = estilo
        self.pergunta.connect(self._da_outra_linha)

    def __call__(self, texto):
        if threading.current_thread() is threading.main_thread():
            return self._abrir(texto)
        caixa = {"pronto": threading.Event(), "sim": False}
        self.pergunta.emit(texto, caixa)
        caixa["pronto"].wait()
        return caixa["sim"]

    def _da_outra_linha(self, texto, caixa):
        try:
            caixa["sim"] = self._abrir(texto)
        finally:
            caixa["pronto"].set()

    def _abrir(self, texto):
        m = QMessageBox(QMessageBox.Question, "Astro", "")
        m.setTextFormat(Qt.PlainText)          # o texto pode vir do modelo: nunca vira HTML
        m.setText(texto[:1500])
        m.setStyleSheet(self.estilo())
        sim = m.addButton("Sim", QMessageBox.AcceptRole)
        nao = m.addButton("Não", QMessageBox.RejectRole)
        m.setDefaultButton(nao)
        m.setEscapeButton(nao)
        m.setWindowFlag(Qt.WindowStaysOnTopHint)
        m.exec()
        return m.clickedButton() is sim


def rodar(orq):
    from astro.voz.falar import Fala
    from astro.voz.ouvir import Ouvido
    app = QApplication.instance() or QApplication([])
    app.setQuitOnLastWindowClosed(False)
    barra = Barra(Tema(orq.cfg["visual"]))
    modelos = orq.pasta / "modelos_voz"
    trabalho = Trabalho(orq, barra, Ouvido(modelos, barra.volume_sinal.emit), Fala(modelos))
    barra.acao.connect(trabalho.botao)
    confirmador = Confirmador(lambda: barra.tema.estilo())
    orq.confirmar = confirmador
    aberto = []                                # um painel por vez

    def abrir_painel():
        if not aberto:
            painel = Painel(orq, Fala(modelos))
            painel.mudou.connect(lambda: barra.mudar_tema(Tema(orq.cfg["visual"])))
            painel.finished.connect(aberto.clear)
            aberto.append(painel)
            painel.show()
        aberto[0].raise_()
        aberto[0].activateWindow()

    def digitar():
        d = QInputDialog()
        d.setStyleSheet(barra.tema.estilo())
        d.setWindowTitle(orq.cfg["geral"]["nome_do_astro"])
        d.setLabelText("O que você precisa?")
        d.resize(460, 120)
        if d.exec() and d.textValue().strip():
            trabalho.pedir(d.textValue().strip())

    def menu(evento):
        m = QMenu()
        m.setStyleSheet(barra.tema.estilo())
        m.addAction("Falar", lambda: trabalho.pedir(None))
        m.addAction("Digitar", digitar)
        m.addAction("Orquestrador do Astro", abrir_painel)
        m.addSeparator()
        m.addAction("Sair", app.quit)
        m.exec(evento.globalPos())

    barra.contextMenuEvent = menu
    barra.show()
    if not orq.config.arquivo.exists():        # primeira vez: já abre para ligar a IA
        abrir_painel()
    trabalho.start()
    codigo = app.exec()
    trabalho.encerrar()
    return codigo
