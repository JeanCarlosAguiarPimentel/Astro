"""Os adaptadores contra respostas no formato real de cada serviço, sem custo."""
import json
from types import SimpleNamespace as Obj

import pytest

from astro.formatos import ErroDoModelo, Ferramenta, Mensagem, Pacote, Resultado
from astro.modelos.ollama import ModeloOllama

HORA = Ferramenta("ver_hora", "Diz a hora.", lambda: Resultado("São 10:00."))


def pacote():
    return Pacote("instruções", [Mensagem("usuario", "oi"), Mensagem("astro", "olá"), Mensagem("usuario", "que horas?")],
                  [HORA])


def test_ollama_conversa_com_ferramenta():
    enviados = []
    respostas = [{"message": {"role": "assistant", "content": "", "tool_calls": [
        {"function": {"name": "ver_hora", "arguments": {}}}]}},
        {"message": {"role": "assistant", "content": "<think>hum</think>São dez horas."}}]

    def baixar(url, dados=None, tempo=0):
        enviados.append((url, json.loads(dados)))
        return json.dumps(respostas.pop(0)).encode()
    m, p = ModeloOllama("qwen3.5:4b", 8192, baixar), pacote()
    r = m.responder(p)
    assert r.pedidos[0].nome == "ver_hora"
    p.passos.append((r, ["São 10:00."]))
    assert m.responder(p).texto == "São dez horas."
    url, corpo = enviados[-1]
    assert url == "http://127.0.0.1:11434/api/chat" and corpo["options"]["num_ctx"] == 8192
    assert [x["role"] for x in corpo["messages"]] == ["system", "user", "assistant", "user", "assistant", "tool"]
    assert corpo["messages"][-1] == {"role": "tool", "tool_name": "ver_hora", "content": "São 10:00."}


def test_ollama_fechado_e_modelo_na_nuvem():
    def baixar(*a, **k):
        raise ConnectionRefusedError
    with pytest.raises(ErroDoModelo, match="não está aberto"):
        ModeloOllama("qwen3.5:4b", 8192, baixar).responder(pacote())
    for nome in ("gpt-oss:120b-cloud", "qwen4:cloud"):
        with pytest.raises(ErroDoModelo):
            ModeloOllama(nome, 8192, baixar)


def test_claude_conversa_com_ferramenta():
    pytest.importorskip("anthropic")
    from astro.modelos.claude import ModeloClaude
    enviados = []
    conteudo = [Obj(type="thinking", thinking=""), Obj(type="tool_use", name="ver_hora", input={}, id="t1")]
    respostas = [Obj(stop_reason="tool_use", content=conteudo),
                 Obj(stop_reason="end_turn", content=[Obj(type="text", text="São dez horas.")])]

    def create(**dados):
        enviados.append(dados)
        return respostas.pop(0)
    cliente = Obj(beta=Obj(messages=Obj(create=create)))
    m, p = ModeloClaude("claude-opus-5-6", cliente=cliente), pacote()
    r = m.responder(p)
    p.passos.append((r, ["São 10:00."]))
    assert m.responder(p).texto == "São dez horas."
    ultimas = enviados[-1]["messages"][-2:]
    assert ultimas[0]["content"] is conteudo           # os blocos voltam sem alteração
    assert ultimas[1]["content"] == [{"type": "tool_result", "tool_use_id": "t1", "content": "São 10:00."}]


def test_claude_com_o_sdk_de_verdade():
    """Usa o SDK real com um servidor falso: pega erro de nome de parâmetro e de tratamento de falha."""
    anthropic = pytest.importorskip("anthropic")
    import http.server
    import threading
    from astro.modelos.claude import ModeloClaude
    recebidos, codigos = [], [200, 401]

    class Servidor(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            recebidos.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            codigo = codigos.pop(0)
            corpo = {"id": "m", "type": "message", "role": "assistant", "model": "claude-opus-5-6",
                     "content": [{"type": "text", "text": "Oi!"}], "stop_reason": "end_turn", "stop_sequence": None,
                     "usage": {"input_tokens": 1, "output_tokens": 1}} if codigo == 200 else {
                         "type": "error", "error": {"type": "authentication_error", "message": "invalid"}}
            self.send_response(codigo)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(corpo).encode())

        def log_message(self, *a):
            pass
    s = http.server.HTTPServer(("127.0.0.1", 0), Servidor)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    try:
        cliente = anthropic.Anthropic(api_key="teste", base_url=f"http://127.0.0.1:{s.server_port}", max_retries=0)
        m = ModeloClaude("claude-opus-5-6", cliente=cliente)
        assert m.responder(pacote()).texto == "Oi!"
        assert recebidos[0]["fallbacks"] == "default" and recebidos[0]["tools"][0]["name"] == "ver_hora"
        with pytest.raises(ErroDoModelo, match="chave"):
            m.responder(pacote())
    finally:
        s.shutdown()
        s.server_close()
