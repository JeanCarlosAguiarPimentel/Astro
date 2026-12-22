from astro.formatos import Ferramenta, Resultado


def criar(cofre, limpar):
    def cartao():
        return "tarefas", {"tarefas": cofre.tarefas()}

    def listar():
        lista = cofre.tarefas()
        if not lista:
            return Resultado("Você não tem tarefas pendentes.", cartao())
        nome = "tarefa" if len(lista) == 1 else "tarefas"
        return Resultado(f"Você tem {len(lista)} {nome}: " + "; ".join(lista) + ".", cartao())

    def adicionar(texto):
        texto = limpar(texto)
        cofre.adicionar_tarefa(texto)
        return Resultado(f"Anotei: {texto}.", cartao())

    def concluir(trecho):
        feita = cofre.concluir_tarefa(trecho)
        return Resultado(f"Tarefa concluída: {feita}." if feita else f"Não achei a tarefa {trecho}.", cartao())

    return [
        Ferramenta("listar_tarefas", "Lista as tarefas pendentes do usuário.", listar),
        Ferramenta("adicionar_tarefa", "Anota uma tarefa nova.", adicionar,
                   {"texto": "A tarefa, em poucas palavras."}),
        Ferramenta("concluir_tarefa", "Marca uma tarefa como feita.", concluir,
                   {"trecho": "Parte do texto exato da tarefa."})]
