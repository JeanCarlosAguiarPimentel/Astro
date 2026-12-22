# Astro

Assistente pessoal que roda no seu PC. Ele fica em uma barra no topo da tela, ouve, responde em voz alta, lembra do que
você contou e guarda tudo em notas que você abre no Obsidian.

- **Seu:** o histórico, as notas e a voz ficam no seu computador. Só o necessário para cada resposta vai para a IA.
- **Seguro:** ele só faz o que está em uma lista. Não abre programas, não roda comandos e não lê seus outros arquivos.
- **Troca de IA sem esquecer:** a memória é do Astro, não do modelo.

## Sumário

1. [Compatibilidade](#compatibilidade)
2. [Instalar](#instalar)
3. [Usar](#usar)
4. [Orquestrador do Astro](#orquestrador-do-astro)
5. [Onde ficam os seus dados](#onde-ficam-os-seus-dados)
6. [Segurança](#segurança)
7. [Como funciona por dentro](#como-funciona-por-dentro)
8. [Mudar o código](#mudar-o-código)
9. [Problemas comuns](#problemas-comuns)
10. [Cópia de segurança e desinstalação](#cópia-de-segurança-e-desinstalação)

## Compatibilidade

| Item | O que funciona |
|---|---|
| Windows 10 e 11, 64 bits | É o sistema para o qual o Astro foi feito |
| Linux | Só o modo terminal e os testes automáticos. A barra não foi testada em uma área de trabalho Linux |
| macOS | Não testado |
| Celular e Windows em ARM | Não funciona |
| Python | 3.12, 3.13 ou 3.14 (recomendado: 3.13) |
| Internet | Na instalação, na conversa com o Claude, no clima e nas notícias. Os outros comandos prontos funcionam sem ela |

A IA roda na nuvem, então o seu PC só precisa dar conta da tela e da voz. Sem IA nenhuma, os comandos prontos continuam
funcionando.

## Instalar

1. Instale o [Python 3.13](https://www.python.org/downloads/).
2. Baixe este projeto: botão verde **Code**, depois **Download ZIP**, e extraia. Se usa o PyCharm, basta **Git > Pull**.
3. Dê dois cliques em `INSTALAR.bat`. Ele baixa os componentes e a voz, e pode demorar.
4. Dê dois cliques em `INICIAR.bat`. A barra aparece no topo da tela e, na primeira vez, o **Orquestrador do Astro** abre.
5. Na aba **IA**, ligue o Claude (veja [Ligar o Claude](#ligar-o-claude)). Na aba **Geral**, escreva o seu nome e a sua
   cidade. Clique em **Salvar**.

Para ver as notas, abra o [Obsidian](https://obsidian.md/), escolha **Abrir pasta como cofre** e aponte para
`C:\Users\<você>\AstroDados\cofre`. O Obsidian é opcional: as notas são arquivos de texto comuns.

## Usar

**Clique na barra e fale**, ou clique com o botão direito e escolha **Digitar**. O **✕** interrompe a qualquer momento.

Estes pedidos funcionam na hora, mesmo sem IA:

| Diga | O que acontece |
|---|---|
| "bom dia" | Hora, clima, tarefas e notícias, em sequência |
| "que horas são" | Hora e data |
| "clima" ou "clima em Recife" | Agora e as próximas horas |
| "adicionar tarefa enviar relatório" ou "me lembra de comprar pão" | Anota em `Tarefas.md`. Não toca alarme |
| "minhas tarefas", "concluir tarefa comprar pão" | Lista ou marca como feita |
| "lembre que meu cachorro se chama Thor" | Guarda o fato para sempre |
| "procure nas notas sobre viagem" | Busca no cofre, com ou sem acento |
| "notícias" | Uma manchete do G1 por assunto |
| "nova conversa" | Começa outra conversa, sem perder os fatos guardados |

Qualquer outra frase vai para a IA escolhida, que também pode usar essas funções.

Prefere texto? No terminal, dentro da pasta do projeto:

```
.venv\Scripts\python main.py --terminal
```

Lá, `/ia` mostra as IAs, `/ia claude-sonnet-5-6` troca, e `/ajuda` mostra o resto.

## Orquestrador do Astro

É o lugar único para comandar o Astro. Botão direito na barra, **Orquestrador do Astro**. As mudanças valem assim que você
salva.

| Aba | O que você ajusta |
|---|---|
| IA | Qual IA ele usa, chave do Claude, teste de conexão |
| Geral | Nome do assistente, como ele chama você, cidade |
| Voz | Falar ou não, voz, velocidade, volume, microfone, precisão ao ouvir |
| Memória | Busca no histórico, apagar uma conversa, cópia de segurança |
| Permissões | Ligar e desligar cada função e ver tudo que foi pedido, permitido e negado |
| Visual | Tema, cor, tamanho e posição da barra |

### Escolher a IA

| IA | Quando usar |
|---|---|
| Claude Opus 5.6 (padrão) | O mais inteligente dos três e o que mais gasta |
| Claude Sonnet 5.6 | Equilíbrio entre inteligência e gasto |
| Claude Haiku 5.5 | O mais simples e o que menos gasta |
| Sem IA | Grátis e sem enviar a conversa. Só entende os comandos prontos |

A memória é a mesma em todas.

### Ligar o Claude

O Claude roda na nuvem e é pago por uso, com cobrança separada da assinatura do claude.ai. Ao ativá-lo, a conversa, o seu
perfil, os fatos guardados e as notas ligadas a cada pergunta são enviados para a Anthropic. O Astro pede a sua
confirmação antes.

Para entrar: `ant auth login   # or set ANTHROPIC_API_KEY, ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart`.
Outra opção é colar uma chave da API na aba **IA**: crie a chave em
[platform.claude.com](https://platform.claude.com), cole, clique em **Salvar** e depois em **Testar conexão**. Ela fica no cofre de credenciais do Windows, nunca em um arquivo.

## Onde ficam os seus dados

Tudo fica em `C:\Users\<você>\AstroDados`, fora do projeto, para nunca ir parar no GitHub:

```
AstroDados/
  cofre/             as notas do Obsidian
    Perfil.md        escreva aqui o que o Astro deve sempre saber sobre você
    Tarefas.md       as tarefas, em caixinhas
    Fatos/           o que você pediu para lembrar
    Projetos/        notas de projetos
    Diario/          uma nota por dia, com o que aconteceu
    .lixeira/        versões antigas de notas apagadas ou reescritas
  astro.db           o histórico completo: mensagens, ações e resumos
  config.json        os ajustes do orquestrador
  modelos_voz/       os modelos de ouvir e falar
  copias/            cópias de segurança
  erros.log          só falhas do programa
```

Para usar outra pasta, crie a variável de ambiente `ASTRO_DADOS` com o caminho.

## Segurança

| Permitido | Só com a sua confirmação | Sempre negado |
|---|---|---|
| Ler e criar notas no cofre | Reescrever ou apagar uma nota | Rodar comandos e abrir programas |
| Hora, clima, notícias e tarefas | Apagar uma conversa | Ler arquivos fora de `AstroDados` |
| Ouvir, quando você clica | Ativar a IA na nuvem | Ler senhas, navegador, e-mail ou registro do Windows |

- **A IA só pede.** Quem decide é a guarda, em código. O que não está na lista é negado, venha o pedido de onde vier.
- **Sites:** as funções só acessam Open-Meteo e G1, e não têm como enviar textos ou arquivos. A conversa vai para a
  Anthropic, só com o Claude ligado. A instalação também baixa de PyPI e Hugging Face.
- **Filtro:** CPF, cartão, senha e chaves são trocados por um aviso antes de salvar ou enviar. Ele não pega tudo: evite
  ditar esses dados.
- **Limite:** o histórico e as notas não são criptografados. Quem entrar na sua conta do Windows consegue lê-los.

## Como funciona por dentro

```
  terminal, barra e painel          mostram e perguntam
             |
          NÚCLEO                    coordena tudo e monta o contexto
             |
          GUARDA                    permite, pede confirmação ou nega
             |
  memória | modelos | ferramentas | voz      não se conhecem entre si
```

O caminho de uma pergunta:

1. A **voz** transforma o som em texto. O **filtro** esconde dados sensíveis.
2. O **núcleo** salva a pergunta e tenta os comandos prontos, que não gastam IA.
3. Se não for um deles, monta o **pacote de contexto**: instruções, perfil, fatos, notas ligadas à pergunta, resumo da
   conversa e últimas mensagens.
4. O **modelo** responde ou pede uma ação. A **guarda** decide, a ação é registrada e o resultado volta para o modelo.
5. A **barra** mostra, a **voz** fala, e a resposta vai para o histórico e o diário.

Todos os modelos recebem o mesmo pacote. É por isso que trocar de IA não apaga a memória. Quando a conversa não cabe no
limite do modelo, a parte antiga é resumida, e as mensagens originais continuam no banco.

| Arquivo | O que faz |
|---|---|
| `main.py` | Liga as peças e inicia |
| `astro/formatos.py` | Os "envelopes" que as peças trocam entre si |
| `astro/nucleo/orquestrador.py` | Recebe a pergunta e coordena a resposta |
| `astro/nucleo/comandos.py` | Entende os pedidos prontos, sem IA |
| `astro/nucleo/contexto.py` | Monta o pacote e resume conversas longas |
| `astro/nucleo/configuracao.py` | Lê, confere e salva os ajustes |
| `astro/seguranca/guarda.py` | A lista de permissões e a proteção de caminhos |
| `astro/seguranca/rede.py` | A lista de sites |
| `astro/seguranca/filtro.py`, `chaves.py` | Dados sensíveis e chaves |
| `astro/memoria/banco.py` | O histórico em SQLite |
| `astro/memoria/cofre.py`, `busca.py`, `copia.py` | Notas, busca e cópia de segurança |
| `astro/modelos/` | Um arquivo para cada IA |
| `astro/ferramentas/` | Hora, clima, notícias, tarefas e notas |
| `astro/voz/` | Ouvir (faster-whisper), falar (Piper) e a instalação |
| `astro/interface/` | Terminal, barra, o orquestrador (`painel.py`) e `tema.json`, com as cores |
| `testes/` | O que garante que uma mudança não quebrou o resto |

A pasta `laboratorio/` guarda as notas de estudo que deram origem ao projeto. O Astro não usa essa pasta.

## Mudar o código

Rode os testes antes e depois de mexer:

```
.venv\Scripts\python -m pytest
```

- **Mudar as cores:** edite `astro/interface/tema.json`. A barra e o painel mudam juntos.
- **Ensinar um comando novo:** acrescente uma linha em `REGRAS`, em `astro/nucleo/comandos.py`.
- **Criar uma ferramenta:** escreva a função em `astro/ferramentas/`, inclua-a em `criar()`, no `__init__.py`, libere o
  nome em `REGRAS`, em `guarda.py`, e dê um nome a ela em `FUNCOES`, em `painel.py`. Se usar um site novo, ele também
  precisa entrar em `rede.py`.
- **Acrescentar uma IA:** siga as instruções no começo de `astro/modelos/__init__.py`.

## Problemas comuns

| O que aparece | O que fazer |
|---|---|
| "Falta ligar o Claude" | No orquestrador, aba **IA**, cole a chave, salve e confirme |
| "A chave do Claude não foi aceita" | Crie outra chave em platform.claude.com e troque na aba **IA** |
| "O Claude recusou o pedido" | A mensagem traz o motivo. Se falar em crédito, confira o saldo em platform.claude.com |
| "A voz ainda não foi instalada" | Rode o `INSTALAR.bat` de novo, com internet |
| "Não consegui usar o microfone" | No Windows: Configurações, Privacidade e segurança, Microfone, e permita aplicativos da área de trabalho. Depois escolha o microfone na aba **Voz** |
| O Windows avisa que o arquivo é desconhecido | Os `.bat` não têm assinatura digital. Você pode abri-los no Bloco de Notas e ler antes |
| Outra falha | Veja o fim de `AstroDados\erros.log` |

## Cópia de segurança e desinstalação

A aba **Memória** cria uma cópia do histórico, das notas e dos ajustes. Para voltar a uma delas, feche o Astro e rode:

```
.venv\Scripts\python main.py --restaurar "C:\Users\<você>\AstroDados\copias\<arquivo>.zip"
```

Para desinstalar:

1. Na aba **IA**, apague a chave do Claude, se tiver guardado uma.
2. Feche o Astro pelo botão direito, em **Sair**, e apague a pasta do projeto.
3. Apague `AstroDados`. Isso remove as notas e todo o histórico, então copie antes o que quiser guardar.

## Componentes

PySide6 (tela), faster-whisper (ouvir), Piper (falar), SQLite (histórico), Claude (IA), Open-Meteo (clima) e
G1 (notícias). O Piper usa a licença GPL-3.0: se um dia você distribuir o Astro como produto, leia essa licença antes.
