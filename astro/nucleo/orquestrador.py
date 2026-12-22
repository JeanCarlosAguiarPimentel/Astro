"""ORQUESTRADOR: recebe a pergunta, coordena as peças e devolve os passos da resposta."""
import copy
import logging
import threading
from datetime import datetime

from astro import ferramentas as caixa
from astro.formatos import AcaoNegada, ErroDoModelo, Mensagem, Passo, Resultado
from astro.memoria.banco import Banco
from astro.memoria.busca import Busca
from astro.memoria.cofre import Cofre
from astro.nucleo.comandos import entender
from astro.nucleo.configuracao import Configuracao
from astro.nucleo.contexto import Contexto
from astro.seguranca import chaves, filtro, rede
from astro.seguranca.guarda import CONFIRMAR, NEGADA, PERMITIDA, Guarda

MAXIMO_DE_RODADAS = 6          # quantas vezes o modelo pode pedir ações em uma pergunta
FORA_DAS_REGRAS = "Isso eu não faço: por segurança, não abro programas nem mexo no Windows."


def criar_modelo(cfg):
    m = cfg["modelo"]
    if m["em_uso"] == "ollama":
        from astro.modelos.ollama import ModeloOllama
        return ModeloOllama(m["ollama_nome"], m["ollama_contexto"], rede.baixar)
    if m["em_uso"] == "claude":
        if not m["nuvem_autorizada"]:
            raise ErroDoModelo("O modelo na nuvem ainda não foi autorizado. Ative no painel, na aba Modelo.")
        try:
            from astro.modelos.claude import ModeloClaude
        except ImportError:
            raise ErroDoModelo("Falta instalar o componente do Claude. Rode o INSTALAR.bat de novo.") from None
        return ModeloClaude(m["claude_nome"], chaves.ler("claude"))
    from astro.modelos.falso import ModeloFalso
    return ModeloFalso()


class Orquestrador:
    def __init__(self, pasta, criar_modelo=criar_modelo, baixar=rede.baixar):
        self.pasta = pasta
        self.config = Configuracao(pasta)
        self.guarda = Guarda(pasta, lambda: self.cfg["ferramentas"]["desligadas"])
        self.banco = Banco(pasta / "astro.db")
        self.cofre = Cofre(pasta / "cofre", self.guarda.caminho)
        self.busca = Busca(pasta / "astro.db", self.cofre)
        self.contexto = Contexto(self.banco, self.cofre, self.busca, filtro.limpar)
        self.ferramentas = caixa.criar(baixar, self.cofre, self.busca,
                                       lambda: self.cfg["geral"]["cidade"], filtro.limpar)
        self._criar_modelo = criar_modelo
        self._vez = threading.Lock()        # uma pergunta por vez
        self.conversa = self.banco.ultima_conversa()
        # A tela troca esta função por uma pergunta de verdade. Sem tela, a resposta é não.
        self.confirmar = lambda pergunta: False

    @property
    def cfg(self):
        return self.config.dados

    def fechar(self):
        self.busca.fechar()
        self.banco.fechar()

    # ---------- perguntas ----------
    def atender(self, frase):
        """Gera os passos da resposta. Quem chama mostra e fala cada um, e pode parar no meio."""
        frase = filtro.limpar(frase.strip())
        if not frase:
            return
        with self._vez:
            conversa, ditos, autor, quem = self.conversa, [], "", "astro"
            self.banco.salvar(conversa, Mensagem("usuario", frase))
            try:
                acao, argumentos = entender(frase)
                if acao == "parar":
                    return
                if acao == "nova_conversa":
                    self.conversa = self.banco.nova_conversa()
                    ditos.append("Começamos uma conversa nova. O que você pediu para lembrar continua guardado.")
                    yield Passo(ditos[0])
                    return
                if acao == "resumo":
                    passos = self._resumo_do_dia()
                elif acao:
                    passos = self._comando(acao, argumentos)
                else:
                    passos = self._conversar(conversa, frase)
                for p in passos:
                    autor = p.modelo or autor
                    if p.texto:
                        ditos.append(p.texto)
                    yield p
            except ErroDoModelo as erro:
                quem = "aviso"          # fica no histórico, mas não entra no contexto do modelo
                ditos.append(str(erro))
                yield Passo(str(erro), ("erro", {"texto": str(erro)}))
            finally:
                # Roda mesmo se a pessoa interromper no meio.
                if ditos:
                    texto = filtro.limpar("\n".join(ditos))
                    self.banco.salvar(conversa, Mensagem(quem, texto, modelo=autor))
                    self._diario(f"**Você:** {frase[:200]} **Astro:** {texto[:200]}", conversa)

    def _diario(self, texto, conversa):
        try:
            self.cofre.diario(texto, conversa)
        except OSError:
            logging.exception("não consegui escrever no diário")   # o banco já guardou

    def _comando(self, acao, argumentos):
        ferramenta = self.ferramentas.get(acao)
        if ferramenta and ferramenta.espera and self.guarda.decidir(acao) == PERMITIDA:
            tipo, dados = ferramenta.espera
            yield Passo(cartao=(tipo, {**dados, "lugar": argumentos.get("cidade") or self.cfg["geral"]["cidade"]}))
        r = self.executar(acao, argumentos)
        if r.passos:
            yield from r.passos
        else:
            yield Passo(r.texto, r.cartao)

    def _resumo_do_dia(self):
        """A sequência do vídeo: cumprimento, hora, clima, tarefas e notícias."""
        h, nome = datetime.now().hour, self.cfg["geral"]["como_me_chamar"]
        oi = "Bom dia" if 5 <= h < 12 else "Boa tarde" if 12 <= h < 18 else "Boa noite"
        yield Passo(f"{oi}{', ' + nome if nome else ''}.")
        for acao in ("ver_hora", "ver_clima", "listar_tarefas", "ver_noticias"):
            if self.guarda.decidir(acao) != PERMITIDA or (acao == "ver_clima" and not self.cfg["geral"]["cidade"]):
                continue
            yield from self._comando(acao, {})

    def _conversar(self, conversa, frase):
        yield Passo(cartao=("pensando", {"texto": "Pensando..."}))
        modelo = self._criar_modelo(self.cfg)
        disponiveis = [f for f in self.ferramentas.values() if self.guarda.decidir(f.nome) != NEGADA]
        pacote = self.contexto.montar(conversa, frase, self.cfg, modelo, disponiveis)
        for _ in range(MAXIMO_DE_RODADAS):
            r = modelo.responder(pacote)
            if not r.pedidos:
                if not r.texto:
                    raise ErroDoModelo("O modelo não respondeu nada. Tente perguntar de outro jeito.")
                yield Passo(filtro.limpar(r.texto), modelo=modelo.nome)
                return
            resultados = []
            for pedido in r.pedidos:
                feito = self.executar(pedido.nome, pedido.argumentos)
                if feito.cartao:
                    yield Passo(cartao=feito.cartao)
                # Corta textos enormes, para uma nota gigante não estourar o limite do modelo.
                resultados.append(filtro.limpar(feito.texto)[:modelo.limite // 2])
            pacote.passos.append((r, resultados))
        raise ErroDoModelo("Parei porque o modelo pediu ações demais para uma pergunta só.")

    # ---------- ações ----------
    def executar(self, nome, argumentos):
        """O único caminho para uma ferramenta: guarda, confirmação, ação e registro."""
        argumentos = argumentos if isinstance(argumentos, dict) else {}
        visiveis = {str(k)[:40]: filtro.limpar(str(v))[:300] for k, v in argumentos.items()}
        decisao, r = self.guarda.decidir(nome), None
        ferramenta = self.ferramentas.get(nome)
        if decisao == NEGADA or ferramenta is None:
            decisao = NEGADA
            if nome in self.cfg["ferramentas"]["desligadas"]:
                r = Resultado("Essa função está desligada no painel, na aba Permissões.")
            else:
                r = Resultado(FORA_DAS_REGRAS)
        elif (faltou := self._conferir(ferramenta, argumentos)):
            decisao, r = "inválida", Resultado(faltou)
        elif decisao == CONFIRMAR:
            detalhes = "\n".join(f"{k}: {v}" for k, v in visiveis.items())
            if self.confirmar(f"O Astro quer usar '{nome.replace('_', ' ')}'.\n\n{detalhes}\n\nPosso continuar?"):
                decisao = "confirmada por você"
            else:
                decisao, r = "recusada por você", Resultado("Você não confirmou, então não fiz.")
        if r is None:
            try:
                r = ferramenta.funcao(**argumentos)
            except AcaoNegada as erro:
                decisao, r = NEGADA, Resultado(str(erro))
            except Exception:              # rede fora do ar, site mudou, arquivo preso...
                logging.exception("falha em %s", nome)
                r = Resultado(f"Não consegui concluir a ação '{nome.replace('_', ' ')}' agora.")
        self.banco.registrar(self.conversa, nome[:60], visiveis, decisao, filtro.limpar(r.texto))
        return r

    @staticmethod
    def _conferir(ferramenta, argumentos):
        for nome, valor in argumentos.items():
            if nome not in ferramenta.parametros or not isinstance(valor, str) or len(valor) > 20_000:
                return f"Argumento inválido: {str(nome)[:40]}."
        for nome in ferramenta.parametros:
            if nome not in ferramenta.opcionais and not argumentos.get(nome, "").strip():
                return f"Faltou informar: {nome}."
        return ""

    # ---------- usado pelo painel e pelo terminal ----------
    def aplicar(self, novo):
        """Salva os ajustes. Passar para a nuvem sempre pede a sua confirmação."""
        novo = copy.deepcopy(novo)
        era_nuvem = self.cfg["modelo"]["em_uso"] == "claude" and self.cfg["modelo"]["nuvem_autorizada"]
        if novo["modelo"]["em_uso"] != "claude":
            novo["modelo"]["nuvem_autorizada"] = False
        elif not era_nuvem:
            sim = self.confirmar("O Claude roda na nuvem e é pago por uso. A conversa, o seu perfil e as notas "
                                 "ligadas a cada pergunta serão enviados para a Anthropic.\n\nQuer ativar?")
            self.banco.registrar(self.conversa, "ativar_nuvem", {"modelo": novo["modelo"]["claude_nome"]},
                                 "confirmada por você" if sim else "recusada por você", "")
            if not sim:
                return False
            novo["modelo"]["nuvem_autorizada"] = True
        self.config.salvar(novo)
        return True

    def apagar_conversa(self, conversa):
        if not self.confirmar("Apagar esta conversa do histórico e do diário? Não dá para desfazer. "
                              "As cópias de segurança antigas ainda podem ter essa conversa."):
            return False
        if not self._vez.acquire(blocking=False):      # esperar aqui travaria a tela
            raise ErroDoModelo("O Astro está respondendo agora. Tente de novo quando ele terminar.")
        try:
            self.banco.apagar_conversa(conversa)
            self.cofre.esquecer_conversa(conversa)
            self.busca.atualizar()
            if conversa == self.conversa:
                self.conversa = self.banco.nova_conversa()
            self.banco.registrar(None, "apagar_conversa", {"conversa": str(conversa)}, "confirmada por você", "")
        finally:
            self._vez.release()
        return True

    def testar_modelo(self, cfg):
        return self._criar_modelo(cfg).testar()
