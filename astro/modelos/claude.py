"""CLAUDE: modelo na nuvem, pago por uso. A conversa sai do PC."""
import anthropic

from astro.formatos import ErroDoModelo, Pedido, Resposta


class ModeloClaude:
    nuvem = True
    limite = 60_000            # o modelo aceita bem mais; o teto menor evita gasto à toa

    def __init__(self, nome, chave="", cliente=None):
        self.modelo = nome
        self.nome = f"claude/{nome}"
        # Sem chave no cofre, o SDK usa o login do "ant auth login", se houver.
        self._cliente = cliente or anthropic.Anthropic(api_key=chave or None, timeout=120.0)

    def _chamar(self, funcao, **dados):
        try:
            return funcao(**dados)
        except anthropic.AuthenticationError:
            raise ErroDoModelo("A chave do Claude não foi aceita. Confira a chave no orquestrador.") from None
        except anthropic.PermissionDeniedError:
            raise ErroDoModelo("Essa chave não tem permissão para usar esse modelo.") from None
        except anthropic.NotFoundError:
            raise ErroDoModelo(f"O modelo {self.modelo} não está disponível para a sua chave.") from None
        except anthropic.RateLimitError:
            raise ErroDoModelo("O limite de uso do Claude foi atingido. Tente daqui a pouco.") from None
        except anthropic.APIStatusError as erro:
            raise ErroDoModelo(f"O Claude recusou o pedido: {erro.message}") from None
        except anthropic.APIConnectionError:
            raise ErroDoModelo("Não consegui falar com o Claude. Confira a internet.") from None
        except (anthropic.AnthropicError, TypeError):
            raise ErroDoModelo("Falta a chave do Claude. Cole a chave no orquestrador, na aba IA.") from None

    def responder(self, pacote):
        mensagens = [{"role": "user" if m.autor == "usuario" else "assistant", "content": m.texto}
                     for m in pacote.mensagens]
        for resposta, resultados in pacote.passos:
            mensagens.append({"role": "assistant", "content": resposta.bruto})
            mensagens.append({"role": "user", "content": [
                {"type": "tool_result", "tool_use_id": p.id, "content": r}
                for p, r in zip(resposta.pedidos, resultados)]})
        # Se o modelo recusar por engano, a própria API tenta outro modelo Claude. O Haiku não tem essa opção.
        extra = {} if "haiku" in self.modelo else {
            "betas": ["server-side-fallback-2026-07-01"], "fallbacks": "default"}
        r = self._chamar(
            self._cliente.beta.messages.create, model=self.modelo, max_tokens=16000,
            system=pacote.sistema, messages=mensagens, output_config={"effort": "low"},
            tools=[{"name": f.nome, "description": f.descricao, "input_schema": f.esquema()}
                   for f in pacote.ferramentas], **extra)
        texto = " ".join(b.text for b in r.content if b.type == "text").strip()
        if r.stop_reason == "tool_use":
            return Resposta(texto, [Pedido(b.name, dict(b.input), b.id) for b in r.content if b.type == "tool_use"],
                            bruto=r.content)
        if r.stop_reason == "refusal":
            texto = "O Claude preferiu não responder a isso."
        return Resposta(texto)

    def testar(self):
        info = self._chamar(self._cliente.models.retrieve, model_id=self.modelo)
        return f"Tudo certo: conectado ao {info.display_name}."
