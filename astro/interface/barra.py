"""BARRA: a faixa no topo da tela. Só desenha; quem decide o que mostrar é o núcleo."""
import math
import time

from PySide6.QtCore import QPointF, QRect, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import (QColor, QFont, QFontMetrics, QGuiApplication, QImage, QLinearGradient, QPainter,
                           QPainterPath, QPen, QRadialGradient)
from PySide6.QtWidgets import QWidget

QUEBRA = Qt.AlignLeft | Qt.AlignTop | Qt.TextWordWrap
TAMANHOS = {"repouso": (120, 30), "ouvindo": (380, 44), "pensando": (380, 44), "relogio": (430, 116),
            "varredura": (560, 210), "clima": (560, 210), "tarefas": (460, 150), "noticia": (640, 268),
            "resumo_noticias": (600, 130), "texto": (520, 120), "erro": (520, 120)}


class Barra(QWidget):
    acao = Signal(str)            # botão clicado: ouvir, fechar, proxima, pular
    mostrar_sinal = Signal(str, object)
    volume_sinal = Signal(float)
    falando_sinal = Signal(bool)

    def __init__(self, tema):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
                         | Qt.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setCursor(Qt.PointingHandCursor)
        self.setAccessibleName("Astro")
        self.setToolTip("Clique para falar. Botão direito para digitar ou ajustar.")
        self.tema, self.falando = tema, False
        self.tipo, self.d = "repouso", {}
        self.larg, self.alt = map(float, TAMANHOS["repouso"])
        self.inicio = time.monotonic()
        self.botoes, self.volumes = [], [0.0] * 7
        # Sinais: o jeito seguro de outra linha de execução mexer na tela.
        self.mostrar_sinal.connect(self.mostrar)
        self.volume_sinal.connect(self._volume)
        self.falando_sinal.connect(self._falando)
        self.relogio = QTimer(self, interval=16, timeout=self._quadro)
        self.mostrar("repouso", {})

    # ---------- estado ----------
    def mudar_tema(self, tema):
        self.tema = tema
        self.relogio.start()

    def mostrar(self, tipo, dados):
        self.tipo, self.d = tipo, dict(dados or {})
        self.inicio = time.monotonic()
        for n in self.d.get("noticias", []):
            if n.get("imagem") and "qimagem" not in n:
                n["qimagem"] = QImage.fromData(n["imagem"])
        self.relogio.start()

    def _volume(self, v):
        self.volumes = self.volumes[1:] + [min(1.0, v * 14)]

    def _falando(self, sim):
        self.falando = sim
        self.relogio.start()

    def _alvo(self):
        larg, alt = TAMANHOS[self.tipo]
        if self.tipo == "tarefas":
            alt = 62 + 25 * max(1, min(6, len(self.d["tarefas"])))
        if self.tipo in ("texto", "erro"):
            f = QFont(self.tema.fonte)
            f.setPixelSize(15)
            caixa = QFontMetrics(f).boundingRect(QRect(0, 0, larg - 44, 5000), int(QUEBRA), self.d["texto"])
            alt = 56 + min(caixa.height(), 320)
        return larg * self.tema.tamanho, alt * self.tema.tamanho

    def _quadro(self):
        larg, alt = self._alvo()
        self.larg += (larg - self.larg) * 0.2
        self.alt += (alt - self.alt) * 0.2
        parou = abs(larg - self.larg) < 0.5 and abs(alt - self.alt) < 0.5
        if parou:
            self.larg, self.alt = float(larg), float(alt)
        tela = QGuiApplication.primaryScreen().geometry()
        sobra = tela.width() - self.larg
        x = {"esquerda": 24, "centro": sobra / 2, "direita": sobra - 24}[self.tema.posicao]
        self.setGeometry(round(tela.x() + x), tela.y(), round(self.larg), round(self.alt))
        self.update()
        if parou and self.tipo == "repouso" and not self.falando:
            self.relogio.stop()   # em repouso não gasta processador

    def mousePressEvent(self, e):
        if e.button() != Qt.LeftButton:
            return
        ponto = e.position() / self.tema.tamanho
        for area, nome in self.botoes:
            if area.contains(ponto):
                self.acao.emit(nome)
                return
        if self.tipo == "repouso":
            self.acao.emit("ouvir")

    # ---------- desenho ----------
    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        self.botoes, self.t = [], time.monotonic() - self.inicio
        s = self.tema.tamanho
        p.scale(s, s)
        w, h = round(self.width() / s), round(self.height() / s)
        r = min(22, h / 2)
        forma = QPainterPath()
        forma.addRoundedRect(QRectF(0, -r, w, h + r - 1), r, r)
        p.fillPath(forma, self.tema.cor("fundo"))
        p.setClipPath(forma)
        p.save()
        if self.tipo != "repouso":
            p.setOpacity(min(1.0, self.t / 0.3))   # o conteúdo aparece aos poucos
        getattr(self, "_" + self.tipo)(p, w, h)
        p.restore()
        if self.tipo in ("ouvindo", "pensando") or self.falando:
            # Pulsa ao ouvir e pensar; fica fixo enquanto fala.
            forca = 230 if self.falando else int(130 + 110 * math.sin(self.t * 5))
            p.setPen(QPen(self.tema.cor("destaque", forca), 3))
            p.setBrush(Qt.NoBrush)
            p.drawPath(forma)

    def _txt(self, p, area, texto, tam, cor="texto", negrito=False, flags=Qt.AlignLeft | Qt.AlignTop):
        f = QFont(self.tema.fonte)
        f.setPixelSize(tam)
        f.setBold(negrito)
        p.setFont(f)
        p.setPen(self.tema.cor(cor))
        if flags & Qt.TextWordWrap:
            # Corta em palavras inteiras, para nenhuma linha aparecer pela metade.
            medir, inteiro = p.fontMetrics(), texto
            while texto and medir.boundingRect(area.toRect(), int(flags), texto).height() > area.height() + 1:
                texto = texto.rstrip(" …").rpartition(" ")[0]
                texto = texto and texto + " …"
            texto = texto or medir.elidedText(inteiro, Qt.ElideRight, int(area.width()))
        else:
            texto = p.fontMetrics().elidedText(texto, Qt.ElideRight, int(area.width()))
        p.drawText(area, int(flags), texto)

    def _botao(self, p, area, nome, texto):
        p.setPen(QPen(self.tema.cor("borda"), 1))
        p.setBrush(self.tema.cor("botao"))
        p.drawRoundedRect(area, area.height() / 2, area.height() / 2)
        self._txt(p, area, texto, 12, "texto", True, Qt.AlignCenter)
        self.botoes.append((area, nome))

    def _fechar(self, p, w):
        area = QRectF(w - 34, 8, 26, 26)
        self._txt(p, area, "✕", 13, "apagado", False, Qt.AlignCenter)
        self.botoes.append((area, "fechar"))

    def _robo(self, p, x, y):
        p.setPen(QPen(self.tema.cor("texto"), 1.8))
        p.setBrush(Qt.NoBrush)
        p.drawRoundedRect(QRectF(x, y, 17, 12), 4, 4)
        p.setPen(Qt.NoPen)
        p.setBrush(self.tema.cor("texto"))
        p.drawEllipse(QPointF(x + 5.5, y + 6), 1.8, 1.8)
        p.drawEllipse(QPointF(x + 11.5, y + 6), 1.8, 1.8)

    def _repouso(self, p, w, h):
        self._robo(p, w / 2 - 26, h / 2 - 7)
        p.setPen(Qt.NoPen)
        for dx, cor in ((8, "azul"), (20, "alerta")):
            p.setBrush(self.tema.cor(cor))
            p.drawEllipse(QPointF(w / 2 + dx, h / 2 - 1), 3, 3)

    def _ouvindo(self, p, w, h):
        self._robo(p, 16, h / 2 - 7)
        p.setPen(Qt.NoPen)
        p.setBrush(self.tema.cor("alerta"))
        p.drawEllipse(QPointF(48, h / 2), 4, 4)
        self._txt(p, QRectF(60, 0, w - 180, h), self.d.get("texto", "Fale..."), 14, "texto", False,
                  Qt.AlignLeft | Qt.AlignVCenter)
        p.setPen(QPen(self.tema.cor("alerta"), 3, Qt.SolidLine, Qt.RoundCap))
        for i, v in enumerate(self.volumes):
            x, m = w - 100 + i * 7, 1 + v * 11
            p.drawLine(QPointF(x, h / 2 - m), QPointF(x, h / 2 + m))
        self._fechar(p, w)

    def _pensando(self, p, w, h):
        self._robo(p, 16, h / 2 - 7)
        self._txt(p, QRectF(46, 0, w - 130, h), self.d.get("texto", "Pensando..."), 14, "texto", False,
                  Qt.AlignLeft | Qt.AlignVCenter)
        p.setPen(Qt.NoPen)
        for i in range(3):
            p.setBrush(self.tema.cor("destaque", int(130 + 120 * math.sin(self.t * 6 - i))))
            p.drawEllipse(QPointF(w - 70 + i * 11, h / 2), 3, 3)
        self._fechar(p, w)

    def _relogio(self, p, w, h):
        d, c = self.d, QPointF(62, h / 2)
        p.setPen(QPen(QColor("#8a8f9c"), 3))
        p.setBrush(QColor("#f1f2f5"))
        p.drawEllipse(c, 27, 27)
        for valor, tam, cor, esp in ((d["h"] % 12 / 12 + d["m"] / 720, 13, QColor("#222222"), 3),
                                     (d["m"] / 60, 20, self.tema.cor("alerta"), 2)):
            a = valor * 2 * math.pi
            p.setPen(QPen(cor, esp, Qt.SolidLine, Qt.RoundCap))
            p.drawLine(c, c + QPointF(math.sin(a) * tam, -math.cos(a) * tam))
        self._txt(p, QRectF(112, 18, w - 150, 18), d["dia_semana"].upper(), 13, "destaque", True)
        self._txt(p, QRectF(112, 34, w - 150, 40), d["hora"], 31, "texto", True)
        self._txt(p, QRectF(112, 77, w - 150, 20), d["data"], 13, "apagado")
        self._fechar(p, w)

    def _varredura(self, p, w, h):
        p.setPen(QPen(self.tema.cor("apagado", 45), 1))
        for x in range(0, w, 28):
            p.drawLine(x, 0, x, h)
        for y in range(0, h, 28):
            p.drawLine(0, y, w, y)
        x = (self.t * 0.75 % 1) * (w + 120) - 60
        feixe = QLinearGradient(x - 60, 0, x + 60, 0)
        feixe.setColorAt(0, self.tema.cor("azul", 0))
        feixe.setColorAt(0.5, self.tema.cor("azul", 150))
        feixe.setColorAt(1, self.tema.cor("azul", 0))
        p.fillRect(QRectF(x - 60, 0, 120, h), feixe)
        centro, raio = QPointF(w * 0.62, h * 0.48), 24 + 12 * math.sin(self.t * 5)
        g = QRadialGradient(centro, raio)
        g.setColorAt(0, self.tema.cor("destaque"))
        g.setColorAt(1, self.tema.cor("destaque", 0))
        p.setPen(Qt.NoPen)
        p.setBrush(g)
        p.drawEllipse(centro, raio, raio)
        p.setBrush(self.tema.cor("fundo", 225))
        p.drawRoundedRect(QRectF(16, h - 76, 250, 60), 12, 12)
        self._txt(p, QRectF(30, h - 68, 225, 20), "VARREDURA METEOROLÓGICA", 13, "destaque", True)
        self._txt(p, QRectF(30, h - 47, 225, 24), self.d.get("lugar", ""), 16, "texto", True)
        self._fechar(p, w)

    def _icone(self, p, x, y, tipo, s=1.0):
        """Ícones desenhados à mão, com o centro em x, y."""
        p.save()
        p.translate(x, y)
        p.scale(s, s)
        p.setPen(Qt.NoPen)
        if tipo in ("sol", "parcial"):
            p.setBrush(self.tema.cor("amarelo"))
            p.drawEllipse(QPointF(0, 0) if tipo == "sol" else QPointF(5, -4), 8, 8)
        if tipo != "sol":
            p.setBrush(self.tema.cor("nuvem"))
            nuvem = QPainterPath()
            nuvem.setFillRule(Qt.WindingFill)
            nuvem.addEllipse(QPointF(-5, 1), 6, 6)
            nuvem.addEllipse(QPointF(3, -2), 7.5, 7.5)
            nuvem.addRoundedRect(QRectF(-12, 0, 24, 8), 4, 4)
            p.drawPath(nuvem)
        if tipo in ("chuva", "raio", "neve"):
            p.setPen(QPen(self.tema.cor({"chuva": "azul", "raio": "amarelo", "neve": "texto"}[tipo]), 2))
            for dx in (-6, 0, 6):
                p.drawLine(QPointF(dx, 10), QPointF(dx - 2, 14))
        p.restore()

    def _clima(self, p, w, h):
        d = self.d
        self._icone(p, 46, 44, d["icone"], 1.9)
        self._txt(p, QRectF(88, 12, 120, 42), f"{d['temp']}°", 34, "texto", True)
        self._txt(p, QRectF(88, 54, 180, 20), d["texto"], 13, "texto", True)
        dir_ = Qt.AlignRight | Qt.AlignTop
        self._txt(p, QRectF(240, 14, w - 282, 20), d["lugar"], 14, "texto", True, dir_)
        self._txt(p, QRectF(240, 34, w - 282, 18), f"Máx {d['max']}° · Mín {d['min']}°", 12, "destaque", True, dir_)
        self._txt(p, QRectF(240, 52, w - 282, 18), f"Chuva {d['chuva']}% · Sensação {d['sensacao']}°",
                  12, "apagado", False, dir_)
        lw, foco = (w - 28 - 4 * 8) / 5, int(self.t / 0.9) % 5
        for i, hora in enumerate(d["horas"]):
            a = QRectF(14 + i * (lw + 8), 86, lw, 110)
            p.setPen(QPen(self.tema.cor("destaque"), 1.5) if i == foco else Qt.NoPen)
            p.setBrush(self.tema.cor("destaque", 90) if i == foco else self.tema.cor("cartao"))
            p.drawRoundedRect(a, 10, 10)
            meio = Qt.AlignHCenter | Qt.AlignTop
            self._txt(p, a.adjusted(0, 8, 0, 0), hora["hora"], 12, "texto", False, meio)
            self._icone(p, a.center().x(), a.y() + 41, hora["icone"], 0.95)
            self._txt(p, a.adjusted(0, 59, 0, 0), f"{hora['temp']}°", 16, "texto", True, meio)
            self._txt(p, a.adjusted(0, 84, 0, 0), f"{hora['chuva']}%", 12, "azul", False, meio)
        self._fechar(p, w)

    def _tarefas(self, p, w, h):
        p.setPen(Qt.NoPen)
        p.setBrush(self.tema.cor("amarelo"))
        p.drawRoundedRect(QRectF(26, 34, 40, 32), 5, 5)
        p.drawRoundedRect(QRectF(26, 28, 18, 12), 3, 3)
        self._txt(p, QRectF(88, 16, 250, 18), "SEU DIA", 13, "destaque", True)
        lista = self.d["tarefas"]
        if not lista:
            self._txt(p, QRectF(88, 40, w - 130, 22), "Nada pendente por aqui.", 14)
        for i, t in enumerate(lista[:6]):
            y = 40 + i * 25
            p.setPen(QPen(self.tema.cor("destaque"), 2))
            p.setBrush(Qt.NoBrush)
            p.drawEllipse(QPointF(95, y + 10), 5, 5)
            resto = f" (+{len(lista) - 6})" if i == 5 and len(lista) > 6 else ""
            self._txt(p, QRectF(110, y, w - 150, 22), t + resto, 14, "texto", True)
        self._fechar(p, w)

    def _foto(self, p, area, n):
        p.save()
        c = QPainterPath()
        c.addRoundedRect(area, 9, 9)
        p.setClipPath(c, Qt.IntersectClip)
        p.fillRect(area, self.tema.cor("botao"))
        img = n.get("qimagem")
        if img is not None and not img.isNull():
            e = max(area.width() / img.width(), area.height() / img.height())
            lw, lh = area.width() / e, area.height() / e
            p.drawImage(area, img, QRectF((img.width() - lw) / 2, (img.height() - lh) / 2, lw, lh))
        p.restore()

    def _noticia(self, p, w, h):
        lista, i = self.d["noticias"], self.d["i"]
        n, quebra = lista[i], QUEBRA
        self._foto(p, QRectF(16, 16, 168, 112), n)
        self._txt(p, QRectF(200, 14, 300, 18), f"{self.d['fonte']} · {i + 1} DE {len(lista)}", 12, "destaque", True)
        self._txt(p, QRectF(200, 32, w - 240, 44), n["titulo"], 16, "texto", True, quebra)
        self._txt(p, QRectF(200, 80, w - 216, 54), n["resumo"], 12, "apagado", False, quebra)
        self._botao(p, QRectF(200, 140, 134, 28), "proxima", "Próxima notícia")
        self._botao(p, QRectF(342, 140, 118, 28), "pular", "Pular notícias")
        self._miniaturas(p, w, 182, lista, i)
        self._fechar(p, w)

    def _miniaturas(self, p, w, y, lista, foco):
        lw = (w - 28 - 8 * (len(lista) - 1)) / len(lista)
        for k, n in enumerate(lista):
            a = QRectF(14 + k * (lw + 8), y, lw, 70)
            p.setPen(QPen(self.tema.cor("destaque"), 1.5) if k == foco else Qt.NoPen)
            p.setBrush(self.tema.cor("cartao"))
            p.drawRoundedRect(a, 10, 10)
            self._foto(p, QRectF(a.x() + 7, y + 13, 42, 44), n)
            self._txt(p, QRectF(a.x() + 55, y + 10, lw - 58, 45), n["titulo"], 10, "texto", True,
                      QUEBRA)

    def _resumo_noticias(self, p, w, h):
        lista = self.d["noticias"]
        self._txt(p, QRectF(20, 10, 300, 18), "RESUMO DE HOJE", 12, "destaque", True)
        self._txt(p, QRectF(20, 27, w - 80, 22), f"{len(lista)} notícias para você", 15, "texto", True)
        self._miniaturas(p, w, 52, lista, -1)
        self._fechar(p, w)

    def _texto(self, p, w, h, cor="destaque"):
        self._txt(p, QRectF(22, 14, w - 70, 18), self.d.get("rotulo", ""), 12, cor, True)
        self._txt(p, QRectF(22, 36, w - 44, h - 44), self.d["texto"], 15, "texto", False, QUEBRA)
        self._fechar(p, w)

    def _erro(self, p, w, h):
        self.d.setdefault("rotulo", "ATENÇÃO")
        self._texto(p, w, h, "alerta")
