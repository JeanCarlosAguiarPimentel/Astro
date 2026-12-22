"""ORQUESTRADOR DO ASTRO: a janela que escolhe a IA e ajusta o resto, em seis abas. Ela só edita a configuração; quem aplica é o núcleo."""
import copy
import threading

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QAbstractItemView, QCheckBox, QColorDialog, QComboBox, QDialog, QFormLayout,
                               QHBoxLayout, QHeaderView, QLabel, QLineEdit, QListWidget, QListWidgetItem,
                               QPushButton, QRadioButton, QSlider, QTableWidget, QTableWidgetItem,
                               QTabWidget, QVBoxLayout, QWidget)

from astro.formatos import ErroDoModelo
from astro.interface.tema import Tema
from astro.memoria import copia
from astro.nucleo.configuracao import IAS, OUVIDOS, VOZES, erros, padrao
from astro.seguranca import chaves

FUNCOES = {"ver_hora": "Ver a hora", "ver_clima": "Ver o clima (internet)", "ver_noticias": "Ver notícias (internet)",
           "listar_tarefas": "Listar tarefas", "adicionar_tarefa": "Adicionar tarefas",
           "concluir_tarefa": "Concluir tarefas", "lembrar": "Lembrar fatos", "buscar_notas": "Procurar nas notas",
           "criar_nota": "Criar notas", "reescrever_nota": "Reescrever notas (sempre pergunta)",
           "apagar_nota": "Apagar notas (sempre pergunta)"}


def _aviso(texto):
    r = QLabel(texto, wordWrap=True)
    r.setObjectName("aviso")
    return r


class Painel(QDialog):
    mudou = Signal()
    _teste_pronto = Signal(str, str)           # (qual teste, resultado)

    def __init__(self, orq, fala):
        super().__init__(None, Qt.Window)
        self.orq, self.fala = orq, fala
        self.setWindowTitle("Orquestrador do Astro")
        self.resize(760, 600)
        self.abas = QTabWidget()
        for titulo, montar in (("IA", self._ia), ("Geral", self._geral), ("Voz", self._voz),
                               ("Memória", self._memoria), ("Permissões", self._permissoes),
                               ("Visual", self._visual)):
            pagina = QWidget()
            montar(pagina)
            self.abas.addTab(pagina, titulo)
        self.estado = QLabel("", wordWrap=True)
        restaurar = QPushButton("Restaurar o padrão", clicked=lambda: self._preencher(padrao()))
        salvar = QPushButton("Salvar", clicked=self.salvar)
        salvar.setObjectName("principal")
        salvar.setDefault(True)
        rodape = QHBoxLayout()
        rodape.addWidget(restaurar)
        rodape.addWidget(self.estado, 1)
        rodape.addWidget(salvar)
        tudo = QVBoxLayout(self)
        tudo.addWidget(self.abas)
        tudo.addLayout(rodape)
        self._teste_pronto.connect(self._mostrar_teste)
        self.setStyleSheet(Tema(orq.cfg["visual"]).estilo())
        self._preencher(orq.cfg)

    # ---------- abas ----------
    def _geral(self, pagina):
        f = QFormLayout(pagina)
        self.nome, self.chamar, self.cidade = QLineEdit(), QLineEdit(), QLineEdit()
        self.cidade.setPlaceholderText("Campinas, São Paulo")
        f.addRow("Nome do assistente", self.nome)
        f.addRow("Como ele chama você", self.chamar)
        f.addRow("Sua cidade", self.cidade)
        f.addRow(_aviso("A cidade só é usada para ver o clima. O nome dela é enviado ao site Open-Meteo."))

    def _voz(self, pagina):
        f = QFormLayout(pagina)
        self.falar = QCheckBox("Responder em voz alta")
        self.voz, self.microfone, self.ouvido = QComboBox(), QComboBox(), QComboBox()
        for codigo, nome in VOZES.items():
            self.voz.addItem(nome, codigo)
        self.microfone.addItem("Padrão do Windows", "")
        try:
            from astro.voz.ouvir import microfones
            for m in microfones():
                self.microfone.addItem(m, m)
        except Exception:                      # PC sem som ou componente faltando
            self.microfone.setToolTip("Não consegui listar os microfones.")
        for t, nome in zip(OUVIDOS, ("Muito leve", "Leve", "Equilibrado", "Mais preciso e lento")):
            self.ouvido.addItem(f"{nome} ({t})", t)
        self.velocidade, l1 = self._regua(50, 200)
        self.volume, l2 = self._regua(0, 100)
        self.testar_voz = QPushButton("Testar a voz", clicked=self._testar_voz)
        self.res_voz = _aviso("")
        f.addRow(self.falar)
        f.addRow("Voz", self.voz)
        f.addRow("Velocidade", l1)
        f.addRow("Volume", l2)
        f.addRow("Microfone", self.microfone)
        f.addRow("Precisão ao ouvir", self.ouvido)
        f.addRow(self.testar_voz, self.res_voz)
        f.addRow(_aviso("Tudo acontece no seu PC. Se mudar a precisão, salve e rode o INSTALAR.bat para baixar o "
                        "novo modelo."))

    def _regua(self, minimo, maximo):
        regua, numero = QSlider(Qt.Horizontal, minimum=minimo, maximum=maximo), QLabel()
        numero.setMinimumWidth(48)
        regua.valueChanged.connect(lambda v: numero.setText(f"{v}%"))
        linha = QHBoxLayout()
        linha.addWidget(regua)
        linha.addWidget(numero)
        return regua, linha

    def _ia(self, pagina):
        v = QVBoxLayout(pagina)
        v.addWidget(QLabel("Qual IA o Astro deve usar?"))
        self.ias = {}
        for codigo, (nome, explicacao) in IAS.items():
            self.ias[codigo] = QRadioButton(nome)
            v.addWidget(self.ias[codigo])
            detalhe = _aviso(explicacao)
            detalhe.setIndent(28)              # alinhado com o nome da IA
            v.addWidget(detalhe)
        self.chave = QLineEdit(echoMode=QLineEdit.Password)
        self.testar_modelo = QPushButton("Testar conexão", clicked=self._testar_modelo)
        apagar = QPushButton("Apagar a chave", clicked=self._apagar_chave)
        self.res_modelo = _aviso("")
        linha = QHBoxLayout()
        linha.addWidget(QLabel("Chave do Claude"))
        linha.addWidget(self.chave, 1)
        linha.addWidget(apagar)
        v.addSpacing(10)
        v.addLayout(linha)
        linha = QHBoxLayout()
        linha.addWidget(self.testar_modelo)
        linha.addWidget(self.res_modelo, 1)
        v.addLayout(linha)
        v.addWidget(_aviso("Trocar de IA não apaga a memória: ela fica no seu PC, e o que importa vai junto com cada "
                           "pergunta. O Claude roda na nuvem, então essa parte sai do seu PC. A chave é criada em "
                           "platform.claude.com e fica no cofre de credenciais do Windows."))
        v.addStretch()
        self._estado_da_chave()

    def _estado_da_chave(self):
        self.chave.setPlaceholderText("Guardada. Cole outra para trocar" if chaves.ler("claude")
                                      else "Nenhuma guardada. Cole aqui")

    def _memoria(self, pagina):
        v = QVBoxLayout(pagina)
        v.addWidget(_aviso(f"Suas notas ficam em {self.orq.cofre.pasta}. No Obsidian, escolha 'Abrir pasta como cofre'."))
        self.procurar = QLineEdit(placeholderText="Procurar no histórico e nas notas")
        self.procurar.returnPressed.connect(self._procurar)
        self.achados = QListWidget(wordWrap=True)
        self.conversas = QListWidget()
        apagar = QPushButton("Apagar a conversa escolhida", clicked=self._apagar_conversa)
        copiar = QPushButton("Criar cópia de segurança", clicked=self._copiar)
        self.res_memoria = _aviso("")
        v.addWidget(self.procurar)
        v.addWidget(self.achados)
        v.addWidget(QLabel("Conversas guardadas"))
        v.addWidget(self.conversas)
        linha = QHBoxLayout()
        linha.addWidget(apagar)
        linha.addWidget(copiar)
        v.addLayout(linha)
        v.addWidget(self.res_memoria)
        self._listar_conversas()

    def _permissoes(self, pagina):
        v = QVBoxLayout(pagina)
        v.addWidget(_aviso("Desmarque o que o Astro não deve fazer. Abrir programas, rodar comandos e ler arquivos fora "
                           "das notas são sempre negados."))
        self.funcoes = QListWidget()
        for codigo, nome in FUNCOES.items():
            item = QListWidgetItem(nome, self.funcoes)
            item.setData(Qt.UserRole, codigo)
            item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsUserCheckable)
            item.setCheckState(Qt.Checked)
        v.addWidget(self.funcoes)
        v.addWidget(QLabel("Últimas ações"))
        linhas = self.orq.banco.acoes()
        t = QTableWidget(len(linhas), 4, editTriggers=QAbstractItemView.NoEditTriggers)
        t.setHorizontalHeaderLabels(["Quando", "Ação", "Pedido", "Decisão"])
        t.verticalHeader().hide()
        for coluna in range(4):
            t.horizontalHeader().setSectionResizeMode(
                coluna, QHeaderView.Stretch if coluna == 2 else QHeaderView.ResizeToContents)
        for i, (data, acao, pedido, decisao, _) in enumerate(linhas):
            for j, valor in enumerate((data[:16].replace("T", " "), acao.replace("_", " "), pedido, decisao)):
                t.setItem(i, j, QTableWidgetItem(valor))
        v.addWidget(t)

    def _visual(self, pagina):
        f = QFormLayout(pagina)
        self.tema, self.posicao = QComboBox(), QComboBox()
        self.tema.addItem("Escuro", "escuro")
        self.tema.addItem("Claro", "claro")
        for p in ("esquerda", "centro", "direita"):
            self.posicao.addItem(p.capitalize(), p)
        self.destaque = QLineEdit(placeholderText="Cor do tema")
        escolher = QPushButton("Escolher cor", clicked=self._escolher_cor)
        linha = QHBoxLayout()
        linha.addWidget(self.destaque)
        linha.addWidget(escolher)
        self.tamanho, l1 = self._regua(80, 160)
        f.addRow("Tema", self.tema)
        f.addRow("Cor de destaque", linha)
        f.addRow("Tamanho da barra", l1)
        f.addRow("Posição da barra", self.posicao)

    # ---------- valores ----------
    @staticmethod
    def _escolher(caixa, valor):
        i = caixa.findData(valor)
        if i < 0 and valor:                    # por exemplo, um microfone desconectado
            caixa.addItem(valor, valor)
            i = caixa.count() - 1
        caixa.setCurrentIndex(max(i, 0))

    def _preencher(self, cfg):
        g, m, v, vis = cfg["geral"], cfg["modelo"], cfg["voz"], cfg["visual"]
        for campo, valor in ((self.nome, g["nome_do_astro"]), (self.chamar, g["como_me_chamar"]),
                             (self.cidade, g["cidade"]), (self.destaque, vis["destaque"])):
            campo.setText(valor)
        self.ias[m["em_uso"]].setChecked(True)
        for caixa, valor in ((self.voz, v["voz"]), (self.microfone, v["microfone"]),
                             (self.ouvido, v["ouvido"]), (self.tema, vis["tema"]), (self.posicao, vis["posicao"])):
            self._escolher(caixa, valor)
        self.falar.setChecked(v["falar"])
        self.velocidade.setValue(round(v["velocidade"] * 100))
        self.volume.setValue(round(v["volume"] * 100))
        self.tamanho.setValue(round(vis["tamanho"] * 100))
        for i in range(self.funcoes.count()):
            item = self.funcoes.item(i)
            desligada = item.data(Qt.UserRole) in cfg["ferramentas"]["desligadas"]
            item.setCheckState(Qt.Unchecked if desligada else Qt.Checked)

    def valores(self):
        novo = copy.deepcopy(self.orq.cfg)
        novo["geral"].update(nome_do_astro=self.nome.text().strip(), como_me_chamar=self.chamar.text().strip(),
                             cidade=self.cidade.text().strip())
        novo["modelo"]["em_uso"] = next(codigo for codigo, botao in self.ias.items() if botao.isChecked())
        novo["voz"].update(falar=self.falar.isChecked(), voz=self.voz.currentData(),
                           velocidade=self.velocidade.value() / 100, volume=self.volume.value() / 100,
                           microfone=self.microfone.currentData(), ouvido=self.ouvido.currentData())
        itens = [self.funcoes.item(i) for i in range(self.funcoes.count())]
        novo["ferramentas"]["desligadas"] = [i.data(Qt.UserRole) for i in itens if i.checkState() == Qt.Unchecked]
        novo["visual"].update(tema=self.tema.currentData(), destaque=self.destaque.text().strip(),
                              tamanho=self.tamanho.value() / 100, posicao=self.posicao.currentData())
        return novo

    def _dizer(self, texto, erro=False):
        self.estado.setObjectName("erro" if erro else "aviso")
        self.estado.setStyleSheet("")          # faz a cor nova valer
        self.estado.setText(texto)

    def salvar(self):
        novo = self.valores()
        achados = erros(novo)
        if achados:
            abas = {"modelo": 0, "geral": 1, "voz": 2, "ferramentas": 4, "visual": 5}
            self.abas.setCurrentIndex(abas[achados[0][0].split(".")[0]])
            return self._dizer(achados[0][1], erro=True)
        try:
            if self.chave.text().strip():
                chaves.salvar("claude", self.chave.text().strip())
                self.chave.clear()
                self._estado_da_chave()
            autorizou = self.orq.aplicar(novo)
        except Exception as erro:
            return self._dizer(f"Não consegui salvar: {erro}", erro=True)
        self.setStyleSheet(Tema(self.orq.cfg["visual"]).estilo())
        self.mudou.emit()
        self.ias[self.orq.cfg["modelo"]["em_uso"]].setChecked(True)
        if autorizou:
            self._dizer("Salvo. As mudanças já estão valendo.")
        else:
            self._dizer("Salvei os outros ajustes, mas o Claude continua desligado.")

    # ---------- botões ----------
    def _em_segundo_plano(self, qual, botao, funcao):
        """Roda sem travar a janela e avisa por sinal quando acabar."""
        botao.setEnabled(False)

        def rodar():
            try:
                texto = funcao()
            except ErroDoModelo as erro:
                texto = str(erro)
            except Exception as erro:
                texto = f"Não funcionou: {erro}"
            try:
                self._teste_pronto.emit(qual, texto)
            except RuntimeError:
                pass                           # a janela já foi fechada
        threading.Thread(target=rodar, daemon=True).start()

    def _mostrar_teste(self, qual, texto):
        botao, rotulo = ((self.testar_voz, self.res_voz) if qual == "voz"
                         else (self.testar_modelo, self.res_modelo))
        botao.setEnabled(True)
        rotulo.setText(texto)

    def _testar_voz(self):
        v = self.valores()["voz"]
        if not self.fala.instalada(v["voz"]):
            return self.res_voz.setText("Essa voz ainda não foi baixada. Rode o INSTALAR.bat.")

        def falar():
            self.fala.parar.clear()
            self.fala.dizer("Olá! Esta é a minha voz.", v["voz"], v["velocidade"], v["volume"])
            return "Ouviu? Se não, confira o volume do Windows."
        self._em_segundo_plano("voz", self.testar_voz, falar)

    def _testar_modelo(self):
        if self.chave.text().strip():
            return self.res_modelo.setText("Salve a chave antes de testar.")
        novo = self.valores()
        self.res_modelo.setText("Testando...")
        self._em_segundo_plano("modelo", self.testar_modelo, lambda: self.orq.testar_modelo(novo))

    def _apagar_chave(self):
        chaves.apagar("claude")
        self._estado_da_chave()
        self.res_modelo.setText("Chave apagada do cofre do Windows.")

    def _listar_conversas(self):
        self.conversas.clear()
        for numero, titulo, inicio, quantas in self.orq.banco.conversas():
            item = QListWidgetItem(f"{inicio[:16].replace('T', ' ')}   {titulo}   ({quantas} mensagens)", self.conversas)
            item.setData(Qt.UserRole, numero)

    def _procurar(self):
        self.achados.clear()
        termo = self.procurar.text().strip()
        if not termo:
            return
        for nome, trecho in self.orq.busca.procurar(termo, 10):
            self.achados.addItem(f"Nota {nome}: {' '.join(trecho.split())}")
        for data, autor, texto, _ in self.orq.banco.procurar(termo):
            quem = "você" if autor == "usuario" else "astro"
            self.achados.addItem(f"{data[:16].replace('T', ' ')} {quem}: {' '.join(texto.split())[:300]}")
        if not self.achados.count():
            self.achados.addItem("Nada encontrado.")

    def _apagar_conversa(self):
        item = self.conversas.currentItem()
        if item is None:
            return self.res_memoria.setText("Escolha uma conversa na lista.")
        try:
            if self.orq.apagar_conversa(item.data(Qt.UserRole)):
                self.res_memoria.setText("Conversa apagada.")
                self._listar_conversas()
        except ErroDoModelo as erro:
            self.res_memoria.setText(str(erro))

    def _copiar(self):
        self.res_memoria.setText(f"Cópia criada em {copia.criar(self.orq.pasta)}")

    def _escolher_cor(self):
        cor = QColorDialog.getColor(QColor(self.destaque.text() or "#a6ff2e"), self)
        if cor.isValid():
            self.destaque.setText(cor.name())
