from astro.formatos import Ferramenta, Resultado


def criar(cofre, busca, limpar):
    def buscar(assunto):
        achadas = busca.procurar(assunto, quantas=5)
        if not achadas:
            return Resultado(f"Não achei notas sobre {assunto}.")
        return Resultado("\n".join(f"{nome}: {trecho}" for nome, trecho in achadas))

    def nova(titulo, texto, pasta="Fatos"):
        nome = cofre.criar(limpar(titulo), limpar(texto), pasta)
        return Resultado(f"Guardei na nota {nome}.")

    def lembrar(fato):
        novo = cofre.lembrar(limpar(fato))
        return Resultado("Vou lembrar disso." if novo else "Eu já sabia disso.")

    def reescrever(nota, texto):
        if not cofre.existe(nota):
            return Resultado(f"Não achei a nota {nota}.")
        cofre.reescrever(nota, limpar(texto))
        return Resultado(f"Reescrevi a nota {nota}. A versão antiga está na pasta .lixeira.")

    def apagar(nota):
        if not cofre.existe(nota):
            return Resultado(f"Não achei a nota {nota}.")
        cofre.apagar(nota)
        return Resultado(f"Tirei a nota {nota} do cofre. Ela está na pasta .lixeira.")

    caminho = "Caminho da nota dentro do cofre, como 'Projetos/Astro.md'."
    return [
        Ferramenta("lembrar", "Guarda um fato curto sobre o usuário para sempre. Use quando ele pedir para "
                   "lembrar ou contar algo duradouro sobre si.", lembrar, {"fato": "O fato, em uma frase."}),
        Ferramenta("buscar_notas", "Procura nas notas do usuário no Obsidian.", buscar,
                   {"assunto": "Palavras do assunto."}),
        Ferramenta("criar_nota", "Cria uma nota no Obsidian, ou acrescenta no fim se ela já existir.", nova,
                   {"titulo": "Título curto.", "texto": "Conteúdo em Markdown.",
                    "pasta": "'Fatos' ou 'Projetos'."}, opcionais=("pasta",)),
        Ferramenta("reescrever_nota", "Troca todo o conteúdo de uma nota. A pessoa precisa confirmar.", reescrever,
                   {"nota": caminho, "texto": "O novo conteúdo inteiro."}),
        Ferramenta("apagar_nota", "Apaga uma nota. A pessoa precisa confirmar.", apagar, {"nota": caminho})]
