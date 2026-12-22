"""TEMA: as cores da barra e do painel vêm de tema.json. Mude lá e tudo muda junto."""
import json
from pathlib import Path

from PySide6.QtGui import QColor


class Tema:
    def __init__(self, visual):
        dados = json.loads((Path(__file__).parent / "tema.json").read_text(encoding="utf-8"))
        self.fonte = dados["fonte"]
        self.cores = dict(dados[visual["tema"]])
        if visual["destaque"]:
            self.cores["destaque"] = visual["destaque"]
        self.tamanho, self.posicao = visual["tamanho"], visual["posicao"]

    def cor(self, nome, transparencia=255):
        c = QColor(self.cores[nome])
        c.setAlpha(transparencia)
        return c

    def sobre_destaque(self):
        """Preto ou branco: o que for mais legível em cima da cor de destaque."""
        c = QColor(self.cores["destaque"])
        return "#000000" if c.red() * 0.299 + c.green() * 0.587 + c.blue() * 0.114 > 140 else "#ffffff"

    def estilo(self):
        """O mesmo tema, no formato que as janelas comuns entendem."""
        c = self.cores
        return f"""
        QWidget {{ background: {c['fundo']}; color: {c['texto']}; font-family: "{self.fonte}"; font-size: 14px; }}
        QTabWidget::pane {{ border: 1px solid {c['borda']}; border-radius: 8px; }}
        QTabBar::tab {{ background: {c['cartao']}; padding: 8px 16px; margin-right: 3px;
                        border-top-left-radius: 8px; border-top-right-radius: 8px; }}
        QTabBar::tab:selected {{ background: {c['destaque']}; color: {self.sobre_destaque()}; }}
        QLineEdit, QComboBox, QSpinBox, QTableWidget, QListWidget {{
            background: {c['cartao']}; border: 1px solid {c['borda']}; border-radius: 6px; padding: 6px; }}
        QLineEdit:focus, QComboBox:focus, QSpinBox:focus {{ border-color: {c['destaque']}; }}
        QHeaderView::section {{ background: {c['botao']}; border: none; padding: 6px; }}
        QPushButton {{ background: {c['botao']}; border: 1px solid {c['borda']}; border-radius: 8px;
                       padding: 8px 14px; }}
        QPushButton:hover, QPushButton:focus {{ border-color: {c['destaque']}; }}
        QPushButton#principal {{ background: {c['destaque']}; color: {self.sobre_destaque()}; font-weight: 600; }}
        QPushButton:disabled {{ color: {c['apagado']}; }}
        QRadioButton {{ font-size: 15px; font-weight: 600; padding-top: 8px; spacing: 10px; }}
        QRadioButton::indicator {{ width: 14px; height: 14px; border-radius: 9px; border: 2px solid {c['apagado']}; }}
        QRadioButton::indicator:checked {{ background: {c['destaque']}; border-color: {c['destaque']}; }}
        QRadioButton:focus {{ color: {c['destaque']}; }}
        QLabel#aviso {{ color: {c['apagado']}; }}
        QLabel#erro {{ color: {c['alerta']}; }}
        QSlider::groove:horizontal {{ height: 4px; background: {c['borda']}; border-radius: 2px; }}
        QSlider::sub-page:horizontal {{ background: {c['destaque']}; border-radius: 2px; }}
        QSlider::handle:horizontal {{ width: 16px; margin: -6px 0; border-radius: 8px; background: {c['texto']}; }}
        QMenu::item {{ padding: 7px 22px; }}
        QMenu::item:selected {{ background: {c['botao']}; }}
        """
