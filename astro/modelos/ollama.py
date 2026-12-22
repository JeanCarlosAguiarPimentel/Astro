"""OLLAMA: modelo que roda no próprio PC, de graça e sem enviar a conversa para fora."""
import json
import re
import urllib.error

from astro.formatos import ErroDoModelo, Pedido, Resposta

ENDERECO = "http://127.0.0.1:11434"


def roda_na_nuvem(nome):
    """O Ollama também oferece modelos "-cloud", que rodam nos servidores dele."""
    return bool(re.search(r"[-:]cloud$", nome.strip().lower()))


class ModeloOllama:
    nuvem = False

    def __init__(self, nome, contexto, baixar):
        if roda_na_nuvem(nome):
            raise ErroDoModelo("Esse modelo do Ollama roda na nuvem. Escolha um sem 'cloud' no nome.")
        self.modelo, self.limite, self._baixar = nome, contexto, baixar
        self.nome = f"ollama/{nome}"

    def _pedir(self, rota, corpo=None, tempo=300):
        dados = None if corpo is None else json.dumps(corpo).encode()
        try:
            return json.loads(self._baixar(ENDERECO + rota, dados=dados, tempo=tempo))
        except urllib.error.HTTPError as erro:
            detalhe = erro.read(500).decode("utf-8", "replace")
            if erro.code == 404:
                raise ErroDoModelo(f"O modelo {self.modelo} não está no seu PC. "
                                   f"No terminal, rode: ollama pull {self.modelo}") from None
            raise ErroDoModelo(f"O Ollama recusou o pedido: {detalhe}") from None
        except TimeoutError:
            raise ErroDoModelo("O modelo local demorou demais. Tente um modelo menor no painel.") from None
        except OSError:
            raise ErroDoModelo("O Ollama não está aberto. Abra o Ollama e tente de novo.") from None
        except ValueError:
            raise ErroDoModelo("O Ollama devolveu uma resposta que não entendi.") from None

    def responder(self, pacote):
        mensagens = [{"role": "system", "content": pacote.sistema}]
        mensagens += [{"role": "user" if m.autor == "usuario" else "assistant", "content": m.texto}
                      for m in pacote.mensagens]
        for resposta, resultados in pacote.passos:
            mensagens.append(resposta.bruto)
            mensagens += [{"role": "tool", "tool_name": p.nome, "content": r}
                          for p, r in zip(resposta.pedidos, resultados)]
        corpo = {"model": self.modelo, "messages": mensagens, "stream": False, "think": False,
                 "options": {"num_ctx": self.limite}}
        if pacote.ferramentas:
            corpo["tools"] = [{"type": "function", "function": {
                "name": f.nome, "description": f.descricao, "parameters": f.esquema()}} for f in pacote.ferramentas]
        msg = self._pedir("/api/chat", corpo).get("message") or {}
        pedidos = [Pedido(c["function"]["name"], c["function"].get("arguments") or {})
                   for c in msg.get("tool_calls") or []]
        texto = re.sub(r"<think>.*?</think>", "", msg.get("content") or "", flags=re.DOTALL).strip()
        return Resposta(texto, pedidos, bruto=msg)

    def testar(self):
        nomes = [m["name"] for m in self._pedir("/api/tags", tempo=5).get("models", [])]
        if self.modelo in nomes or f"{self.modelo}:latest" in nomes:
            return f"Tudo certo: {self.modelo} está pronto no seu PC."
        raise ErroDoModelo(f"O Ollama está aberto, mas falta o modelo. No terminal, rode: ollama pull {self.modelo}")
