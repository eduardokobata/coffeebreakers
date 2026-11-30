<div align="center">
  <img src="images/logo1_transparent.png" alt="Logo Marco" width="260" />

  <h1>Marco</h1>
  <p><strong>Aprenda no seu ritmo, um marco de cada vez.</strong></p>
  <p>
    Um companheiro de estudos de <strong>Matemática e Língua Portuguesa</strong> para os anos finais do Ensino Fundamental (6º ao 9º ano), que funciona na web e no WhatsApp, aproxima aluno, família e escola e segue a BNCC.
  </p>
</div>

---

## Por que o Marco existe

Todo professor conhece a cena: o aluno erra uma equação do 1º grau, mas o problema real não está ali, e sim nas frações que ficaram mal resolvidas lá no 6º ano. Uma correção comum só diz que a resposta está errada. O Marco tenta descobrir **por que** está errada.

Para isso, ele acompanha quanto o aluno domina cada habilidade da BNCC (com *Bayesian Knowledge Tracing*, o BKT) e, quando algo dá errado, **volta pelos pré-requisitos até achar a lacuna de verdade**. Aí monta uma revisão curta só com o que falta e traz o aluno de volta ao ponto onde ele estava. Nada de recomeçar do zero.

E como estudar não é só coisa do aluno, o Marco também conversa com quem está em volta. O estudante pode usar o app no navegador ou **mandar mensagem pelo WhatsApp**. Os responsáveis acompanham o progresso numa linguagem sem jargão, os professores enxergam onde a turma está travando e a escola organiza tudo com o consentimento da família em primeiro lugar.

---

## Como o Marco funciona

### O grafo de conhecimento (BNCC)

Por dentro, cada disciplina é uma rede de habilidades. Na tela, essa rede aparece como trilhas em três níveis: **Capítulo (Unidade Temática ou Eixo) → Seção (Objeto de Conhecimento) → Nó (Habilidade BNCC)**.

* **Pré-requisitos que atravessam capítulos:** a BNCC organiza as habilidades por ano e tema, mas não diz o que depende do quê. O Marco liga isso com setas do pré-requisito para o conteúdo seguinte, inclusive entre capítulos diferentes. Um exemplo: *Somar e subtrair frações* (Números) é base para *Resolver equações do 1º grau* (Álgebra), que por sua vez leva ao *Teorema de Pitágoras*.
* **Um grafo para todos, um caminho para cada um:** todos os alunos partem do mesmo grafo-base, cujos vínculos são uma proposta pedagógica que passa pela validação de educadores. Cada aluno ganha ainda uma **camada pessoal**: se o diagnóstico descobre que frações costumam ser a pedra no sapato *dele*, da próxima vez esse caminho é investigado primeiro.
* **Domínio e diagnóstico:** cada habilidade tem uma probabilidade de domínio. A partir de `80%` ela conta como concluída e libera as seguintes; abaixo de `50%`, entra em reforço. Quando o aluno erra, o diagnóstico faz algumas perguntas curtas nos pré-requisitos diretos, desce só por onde houver falha (até 6 questões e 3 níveis de profundidade), encontra a lacuna raiz e encaixa uma **seção de revisão** no próprio fluxo de estudo.

### Inteligência artificial com rédea curta

O Marco usa modelos de linguagem (LLMs), mas **nunca para decidir o que o aluno aprende**. Atualizar o domínio, escolher a próxima questão, percorrer o grafo e corrigir respostas são tarefas de código determinístico, que é rápido, previsível e barato.

A IA entra em pontos específicos, sempre com verificação e com um plano B:

* **Explicações em três profundidades** (*curta*, *padrão* e *aprofundada*): cada variante é gerada **uma única vez por habilidade** e reaproveitada por todos os alunos. Antes de aparecer, passa por conferência automática das contas e de ancoragem no material de referência. Se reprovar, o aluno vê a versão aprovada.
* **Tira-dúvidas depois do erro:** quando o aluno erra uma questão, pode conversar com o Marco sobre *aquela* questão (até 8 perguntas). O modelo só recebe a questão, a resolução aprovada e o conteúdo da habilidade, e a resposta é conferida por código antes de chegar ao aluno.
* **Relatórios diários:** o código calcula os fatos e a IA só escreve o texto, em três tons: gentil para o aluno, simples para o responsável e com códigos BNCC para o professor. Um validador barra qualquer número que não esteja nos fatos e qualquer linguagem alarmista.
* **Tarefas do professor por foto ou PDF:** OCR e LLM separam os enunciados e as alternativas, **sem gabarito**. Quem confere e informa a resposta certa é o professor.
* **Apoio à curadoria:** rascunhos de novas questões e propostas de novos vínculos no grafo. Nada disso chega ao aluno sem a aprovação de um educador.
* **Rótulos de confiança:** todo conteúdo mostra de onde veio: *Aprovado*, *Gerado por IA e validado por um profissional*, *Gerado por IA, pode conter erros* ou *Conteúdo do professor*. Se a IA falhar ou a verificação recusar, o sistema volta sozinho para a versão aprovada ou para um texto padrão.

---

## O que dá para fazer

### Aluno
* **Estudo adaptativo:** as questões acompanham o nível atual de cada habilidade e, a cada erro, o Marco investiga as bases (inclusive de capítulos anteriores) e monta uma revisão sob medida.
* **Nivelamento:** uma avaliação inicial adaptativa, completa ou rápida (10 questões), que espalha as estimativas pelo grafo para ninguém começar do zero nem pular etapas.
* **Explicações no seu ritmo:** versões curta, padrão e aprofundada, exemplos resolvidos, botão **Ouvir** (narração pela voz do próprio navegador) e um botão **"Isto parece errado"** para sinalizar problemas.
* **Estudo pelo WhatsApp:** depois de vincular o número com um código de uso único, o aluno faz o nivelamento, responde questões, passa pelas revisões e joga minijogos direto na conversa. É só mandar `COMEÇAR`, `JOGOS`, `PARAR` ou `AJUDA`.
* **Minijogos:** *Reta numérica*, *Pares de memória*, *Balança equilibrada*, *Chuva de respostas* e *Palavra secreta*. Cada partida é gerada por código e só fica jogável depois de passar por uma autoverificação.
* **Gamificação:** Chispas (os pontos do Marco), níveis, sequência de dias, conquistas e as skins do Marcobô, o mascote do app.
* **Tarefas de casa** enviadas pelo professor, com o gabarito revelado só depois da resposta.

### Responsável
* **Consentimento nas suas mãos (LGPD e ECA Digital):** sem a autorização do responsável, o aluno não estuda e não entra em turma. Retirar o consentimento tira a criança das turmas na hora.
* **Progresso em linguagem simples:** domínio por capítulo, revisões em andamento explicadas sem alarme, relatório diário e exportação em PDF.
* **WhatsApp com segurança:** o responsável cadastra o número da criança e gera um código temporário; a criança confirma pelo bot com `VINCULAR <código>`.

### Professor
* **Painel da turma:** mapa de calor de alunos × capítulos, lacunas que se repetem na turma e, para cada aluno, o que já concluiu, o que está em reforço e há quanto tempo não estuda.
* **Tarefas de casa:** criadas no formulário (com pesos por habilidade BNCC) ou enviadas por foto/PDF, com extração automática dos enunciados.
* **Cadastro de alunos** vinculados a um responsável.
* **Curadoria:** validar ou rejeitar explicações geradas, aprovar rascunhos de questões, avaliar propostas de novos vínculos e suspender questões sinalizadas.
* **Relatórios** individuais e da turma, com PDF.

### Equipe da escola
* **Turmas:** criação de turmas do 1º ao 9º ano (até 20 alunos cada), professores responsáveis e alocação de alunos. O sistema bloqueia, com uma mensagem clara, quem ainda não tem autorização do responsável.
* **Professores e alunos:** cadastro de professores e uma visão de todos os alunos da escola, com filtros como "sem turma" e "sem autorização".
* **Acompanhamento:** retenção semanal, uso dos recursos e minijogos mais jogados. O próprio painel lembra que popularidade não é o mesmo que aprendizagem.

### Para todo mundo
* **Tema claro e escuro**, que segue o sistema por padrão.
* **Acessibilidade:** tamanho do texto, leitura facilitada (mais espaço entre letras e linhas), alto contraste e opção de reduzir animações.
* Páginas públicas de **Sobre nós** e **Perguntas frequentes**.

---

## Curiosidades

* 🤖 **Conheça o Marcobô.** O mascote é um robozinho desenhado em SVG, com 8 skins (Clássico, Explorador, Cientista, Astronauta, Karateca, Gamer, Detetive e Músico), cada uma com versão feminina. A única forma de liberar uma skin é juntar Chispas.
* 🌱 **De semente a floresta.** Cada disciplina tem uma barra de habilidades no estilo RPG, com 10 estágios que vão de *Semente* até *Floresta antiga*.
* ✨ **Chispas não compram nota.** Elas sobem o nível e liberam skins, mas não mexem no domínio. Só acertar questões faz o domínio subir.
* 🎮 **Jogo é jogo.** O placar dos minijogos pesa só 20% no domínio, porque reflexo e velocidade não medem aprendizado. Errar dentro do jogo também não abre diagnóstico. No fim, um desafio com uma questão de verdade conta normalmente.
* 🔤 **Sem colar na Palavra secreta.** A palavra nunca vai para o navegador: cada palpite é conferido no servidor.
* 🕵️ **Diagnóstico sem cara de prova.** O Marco não reabre um diagnóstico na mesma habilidade em menos de 30 minutos. Quem concluir uma revisão ganha a conquista *Detetive das bases*.
* 🔥 **Sequência generosa.** A sequência de dias usa o horário de Brasília e só se quebra no fim do dia seguinte, então um dia corrido não apaga semanas de esforço.
* 📊 **Relatório honesto.** Com menos de 5 respostas, o relatório diz que ainda há poucos dados em vez de inventar uma análise.
* 🧪 **Histórico simulado de verdade.** As ~1.600 respostas de demonstração foram geradas pelos mesmos serviços que o app usa em produção (nivelamento, BKT, diagnóstico), e não escritas à mão.
* 🔒 **Privacidade no WhatsApp.** O bot não guarda o texto das mensagens, e os logs nunca registram telefone nem conteúdo.
* 📚 **Em números:** 41 habilidades BNCC (25 de Matemática e 16 de Português), 54 vínculos de pré-requisito (22 entre capítulos), 167 questões curadas, 39 variações de minijogos aprovadas e mais de 280 testes automatizados.

---

## Como rodar o projeto

### Pré-requisitos
* **Docker** com **Docker Compose** (v1.25+ ou v2; o Makefile descobre sozinho qual está instalado).

> Não é preciso instalar Python nem Node.js na máquina: tudo roda em containers.

### 1. Subir a aplicação (web, API e banco)

```bash
# 1. Crie o arquivo de ambiente (opcional: os padrões já funcionam com a IA simulada)
cp .env.example .env

# 2. Suba PostgreSQL, API (FastAPI) e front-end (React/Vite)
make up
```

Na primeira vez, o banco é preenchido automaticamente com o **seed completo**: grafo BNCC de Matemática e Língua Portuguesa, questões curadas, contas de demonstração e histórico simulado.

### 2. Acessar

* **Aplicação web:** http://localhost:5173
* **Documentação da API (Swagger):** http://localhost:8000/docs
* **Health check:** http://localhost:8000/api/health

### 3. Comandos úteis

```bash
make seed           # Recria o banco com o seed completo (~10 s, inclui histórico simulado)
make seed-light     # Recria o banco só com grafo, conteúdo e contas (sem histórico)
make test           # Testes unitários e de integração (SQLite em memória)
make test-domain    # Só os testes das regras de domínio
make test-pg        # A mesma suíte contra o PostgreSQL
make web-build      # Typecheck e build de produção do front-end
make daily-reports  # Gera o lote diário de relatórios
make smoke          # Teste ponta a ponta contra a API no ar (rode `make up` antes)
make logs           # Acompanha os logs da API e do front-end
make shell          # Abre um terminal no container da API
make down           # Encerra os containers (inclusive os do WhatsApp)
```

### 4. Usar uma IA de verdade (opcional)

Por padrão, o Marco usa um provedor **simulado** (`LLM_PROVIDER=mock`), que funciona sem internet e sem custo. Para usar um modelo real, configure no `.env`:

* **Google Gemini:** `LLM_PROVIDER=gemini` e `GEMINI_API_KEY`.
* **Anthropic Claude:** `LLM_PROVIDER=anthropic` e `ANTHROPIC_API_KEY`.

O modelo pode ser trocado com `LLM_MODEL`, e o OCR de fotos e PDFs com `OCR_PROVIDER`.

### 5. Ligar o WhatsApp (Evolution API, opcional)

1. No `.env`, configure `EVOLUTION_API_KEY`, `WHATSAPP_WEBHOOK_SECRET` e `EVOLUTION_INSTANCE`.
2. Defina `EVOLUTION_BASE_URL=http://evolution:8080` e `EVOLUTION_WEBHOOK_URL=http://api:8000/api/whatsapp/webhook/<segredo>`.
3. Suba os serviços com o WhatsApp:
   ```bash
   make up-whatsapp
   ```
4. Abra http://localhost:8080/docs, use o header `apikey` para criar a instância e leia o QR Code com um número de teste.

---

## Contas de demonstração

Todas usam a senha **`demo123`** e também aparecem como "Acesso rápido" na tela de login:

| Perfil | E-mail | O que dá para testar |
| :--- | :--- | :--- |
| **Aluno (7º ano)** | `lucas@aluno.demo` | 3 semanas de histórico e uma revisão aberta (frações → equações, entre capítulos) |
| **Aluna (6º ano)** | `bia@aluno.demo` | Conta nova com consentimento; começa pelo nivelamento |
| **Aluno (6º ano)** | `pedro@aluno.demo` | Sem consentimento do responsável: acesso bloqueado até a autorização |
| **Aluno (9º ano)** | `rafa@aluno.demo` | Estuda por conta própria, sem escola |
| **Responsável** | `maria@familia.demo` | Mãe de Lucas e Bia; vê relatórios e gerencia autorizações |
| **Responsável** | `joao@familia.demo` | Pai de Pedro; pode dar o consentimento que falta |
| **Responsável** | `rita@familia.demo` | Mãe de Rafa |
| **Professora** | `prof.ana@escola.demo` | Turmas 6º A e 7º B com histórico simulado, tarefas, painel de lacunas e curadoria |
| **Equipe da escola** | `admin@escola.demo` | Turmas, professores, alocação de alunos e acompanhamento |

---

## Arquitetura e tecnologias

* **Front-end:** React 18, TypeScript, Vite, Tailwind CSS e Recharts, com layout *mobile-first*.
* **Back-end:** Python 3.12, FastAPI, SQLAlchemy 2 e Pydantic v2.
* **Banco de dados:** PostgreSQL 16 (os testes de integração usam SQLite em memória).
* **Motor pedagógico:** BKT de 4 parâmetros com atualização ponderada para questões de mais de uma habilidade, grafo de habilidades BNCC, seletor adaptativo, diagnóstico de pré-requisitos e validadores de conteúdo e relatórios. As regras ficam em `backend/app/domain/`, sem depender de banco nem de IA.
* **Integrações opcionais:** Evolution API (WhatsApp) e provedores de LLM (simulado, Google Gemini ou Anthropic Claude), escolhidos por variável de ambiente.

---

## Documentação adicional

* [Documentação técnica detalhada](README2.md): rotas da API, regras do motor adaptativo, seed, decisões de projeto e limites conhecidos da PoC.
* [Contrato de produto da experiência no WhatsApp](docs/contrato-produto-whatsapp.md)
* [Documento de design](docs/docs.pdf)
