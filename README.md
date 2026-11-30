<div align="center">

  <img src="images/logo1_transparent.png" alt="Logo Marco" width="260" />

  <h1>Marco</h1>
  <p><strong>Aprenda no seu ritmo, um marco de cada vez.</strong></p>
  <p>
    Plataforma de apoio ao ensino de Matemática e Língua Portuguesa no Ensino Fundamental.
    O Marco conecta alunos, responsáveis, professores e escolas e utiliza a BNCC para
    organizar os conteúdos e acompanhar a aprendizagem.
  </p>

</div>

---

## Sobre o Projeto

O Marco acompanha a aprendizagem dos estudantes por habilidade, em vez de olhar apenas para notas ou acertos isolados. Para isso, organiza os conteúdos de Matemática e Língua Portuguesa em uma rede baseada na BNCC e relaciona habilidades que servem de pré-requisito umas para as outras.

Essa relação é importante porque uma dificuldade nem sempre começa no conteúdo que o aluno está estudando. Um erro em equações do 1º grau, por exemplo, pode estar ligado a uma dificuldade anterior com frações. Quando identifica esse tipo de situação, o Marco verifica os pré-requisitos e pode recomendar uma revisão antes de o estudante continuar.

A ideia é identificar lacunas enquanto ainda podem ser trabalhadas, evitando que dificuldades em conteúdos básicos se acumulem e prejudiquem o aprendizado de assuntos mais avançados.

O aluno acessa as atividades pela plataforma web ou pelo **WhatsApp**. Responsáveis, professores e gestores também contam com áreas próprias para acompanhar o progresso e organizar as atividades escolares.

---

## Como o Marco Funciona

### Grafo de habilidades baseado na BNCC

A estrutura pedagógica do Marco é organizada em uma rede de habilidades de Matemática e Língua Portuguesa. Na interface, ela aparece em três níveis:

**Capítulo (Unidade Temática / Eixo) → Seção (Objeto de Conhecimento) → Nó (Habilidade BNCC)**.

O grafo representa as relações entre os conteúdos por meio de alguns mecanismos:

- **Relações de pré-requisito:** a BNCC organiza as habilidades por ano e tema, mas nem sempre explicita todas as dependências entre elas. O Marco adiciona ligações direcionadas para indicar quais conhecimentos servem de base para outros. Essas relações também podem conectar capítulos diferentes da mesma disciplina. Por exemplo, somar e subtrair frações pode ser um pré-requisito para resolver equações do 1º grau.
- **Grafo compartilhado e histórico individual:** todos os alunos partem de uma estrutura comum, cujas relações são revisadas por educadores. O histórico de cada estudante também é considerado: seus acertos e erros ajustam os pesos e a ordem em que os pré-requisitos são investigados.
- **Estimativa de domínio e diagnóstico:** o sistema utiliza BKT para estimar o domínio de cada habilidade. Uma habilidade é considerada concluída quando a probabilidade de domínio chega a `80%`. Abaixo de `50%`, ela entra em processo de remediação. Quando o aluno erra ou fica abaixo desse limite, o sistema verifica os pré-requisitos diretos em busca de uma dificuldade anterior. Se necessário, inclui uma etapa de revisão antes de retomar o conteúdo.

### Questões e uso de inteligência artificial

As questões dos quizzes são determinísticas e passam por revisão de professores. A seleção das questões e a correção das respostas seguem regras definidas pelo sistema; não são geradas livremente por um modelo de linguagem durante a atividade.

O chatbot com inteligência artificial tem uma função mais restrita: fica disponível durante os quizzes para responder às dúvidas do aluno sobre as questões e os conteúdos envolvidos. Ele é um apoio durante a resolução, não o responsável por criar as atividades ou decidir o percurso de aprendizagem.

Os modelos de linguagem também são usados em outras tarefas específicas:

- **Explicações de conteúdo:** geração de explicações curtas, padrão ou aprofundadas, além de narrações em áudio. Cada versão é gerada uma vez por habilidade e pode ser reutilizada por todos os alunos. Antes de ser disponibilizada, passa por verificações automáticas de cálculos e conferência com materiais de referência.
- **Apoio à curadoria:** auxílio na classificação inicial de questões e na sugestão de relações entre pré-requisitos. As sugestões precisam ser avaliadas por educadores antes de serem incorporadas à plataforma.
- **Relatórios pedagógicos:** geração diária de resumos para cada perfil. Os textos variam conforme o público: linguagem mais próxima para o aluno, explicações simples para os responsáveis e referências à BNCC para os professores. Os dados vêm dos cálculos do sistema, e um validador evita a inclusão de números sem respaldo ou de linguagem alarmista.
- **Digitalização de atividades:** extração de enunciados de fotos e PDFs por meio de OCR e LLM. O professor confere o conteúdo extraído e define o gabarito.
- **Origem do conteúdo e alternativas de segurança:** a plataforma identifica a procedência dos conteúdos com rótulos como *Aprovado*, *Gerado por IA e validado por um profissional*, *Gerado por IA, pode conter erros* e *Conteúdo do professor*. Se uma verificação ou chamada de API falhar, o Marco utiliza uma versão aprovada ou um modelo de resposta determinístico.

O motor pedagógico não depende de LLMs para estimar domínio, percorrer o grafo, selecionar questões ou corrigir respostas. Essas etapas são executadas por código determinístico.

---

## Funcionalidades Principais

### Para o aluno

- **Estudo e revisão por habilidade:** as questões são selecionadas de acordo com a estimativa de domínio. Quando surge uma dificuldade, o sistema verifica os pré-requisitos, inclusive os de capítulos anteriores, e pode montar uma sequência de revisão.
- **Nivelamento inicial:** avaliação adaptativa, disponível em uma versão completa ou rápida, que estima o domínio das habilidades e atualiza essas estimativas ao longo do grafo.
- **Explicações em diferentes níveis:** conteúdos em versões curta, padrão ou aprofundada, com exemplos resolvidos e narração por voz no navegador. As explicações também mostram informações sobre sua curadoria e confiabilidade.
- **Chatbot durante os quizzes:** permite que o aluno tire dúvidas sobre as questões e os conteúdos enquanto resolve as atividades.
- **Acesso pelo WhatsApp:** permite vincular a conta, fazer o nivelamento, resolver questões, revisar conteúdos e receber desafios diários pelo celular.
- **Jogos e recursos de gamificação:** atividades com verificação automática, como *Reta Numérica*, *Pares de Memória*, *Balança*, *Chuva de Respostas* e *Palavra Secreta*. O aluno também pode acumular XP, manter uma sequência diária de estudos, conquistar medalhas e desbloquear avatares.

### Para responsáveis

- **Consentimento e privacidade:** gerenciamento das autorizações para o tratamento de dados e para a participação do aluno em turmas escolares, considerando a LGPD e o ECA Digital.
- **Acompanhamento do desempenho:** consulta ao progresso por capítulo, às revisões em andamento e aos relatórios periódicos. Os dados podem ser exportados em PDF e são apresentados sem depender de termos técnicos.
- **Vinculação com o WhatsApp:** geração de códigos temporários e de uso único para associar o número do aluno ao bot educativo.

### Para professores

- **Painel da turma:** visualização do domínio por capítulo em um mapa de calor, identificação de dificuldades recorrentes e acompanhamento individual do engajamento.
- **Criação e digitalização de atividades:** cadastro manual de tarefas, com pesos associados às habilidades da BNCC, ou envio de fotos e PDFs para extração dos enunciados.
- **Revisão de conteúdo:** análise e aprovação de explicações e sugestões de novas relações entre habilidades.

### Para gestores escolares

- **Organização das turmas:** criação e gerenciamento de turmas, associação de professores e alocação de alunos, respeitando as regras de consentimento e os limites de capacidade.
- **Relatórios e indicadores:** consulta a dados consolidados de retenção e uso da plataforma, além da exportação de relatórios em PDF com trilha de auditoria.

---

## Como Rodar o Projeto

### Pré-requisitos

- **Docker**
- **Docker Compose** (v1.25 ou superior, ou v2)

Não é necessário instalar Python ou Node.js na máquina: os serviços da aplicação são executados em containers.

### 1. Iniciar a aplicação

```bash
# 1. Crie o arquivo de ambiente (opcional; os valores padrão funcionam em modo local/mock)
cp .env.example .env

# 2. Inicie o PostgreSQL, a API (FastAPI) e o front-end (React/Vite)
make up
```

Na primeira execução, o banco é preenchido automaticamente com os dados iniciais (*seed*). Eles incluem o grafo da BNCC para Matemática e Língua Portuguesa, questões revisadas, contas de demonstração e um histórico simulado.

### 2. Acessar os serviços

- **Aplicação web:** http://localhost:5173
- **Documentação da API (Swagger):** http://localhost:8000/docs
- **Verificação de saúde da API:** http://localhost:8000/api/health

### 3. Comandos úteis

```bash
make seed           # Recria o banco com todos os dados de demonstração (~10s, incluindo histórico simulado)
make seed-light     # Recria o banco com grafo, conteúdo e contas, sem histórico
make test           # Executa os testes unitários e de integração (SQLite)
make test-pg        # Executa os testes usando PostgreSQL
make web-build      # Executa o typecheck e gera o build de produção do front-end
make daily-reports  # Gera o lote diário de relatórios pedagógicos
make smoke          # Executa um teste ponta a ponta na API em execução
make down           # Encerra os containers
```

### 4. Habilitar a integração com WhatsApp (opcional)

A integração utiliza a Evolution API.

1. Configure `EVOLUTION_API_KEY`, `WHATSAPP_WEBHOOK_SECRET` e `EVOLUTION_INSTANCE` no arquivo `.env`.
2. Defina as URLs:

   ```env
   EVOLUTION_BASE_URL=http://evolution:8080
   EVOLUTION_WEBHOOK_URL=http://api:8000/api/whatsapp/webhook/<segredo>
   ```

3. Inicie os serviços com suporte ao WhatsApp:

   ```bash
   make up-whatsapp
   ```

4. Acesse http://localhost:8080/docs usando o header `apikey`. Nessa interface, crie a instância e leia o QR Code com um número de teste.

---

## Contas de Demonstração

As contas abaixo são criadas pelo *seed*. Todas utilizam a senha `demo123`. Também é possível entrar nelas diretamente pela tela de login.

| Perfil | E-mail | Cenário de teste |
| :--- | :--- | :--- |
| **Aluno (7º ano)** | `lucas@aluno.demo` | Tem três semanas de histórico e uma revisão aberta (frações → equações). |
| **Aluna (6º ano)** | `bia@aluno.demo` | Conta nova, com consentimento ativo; começa pelo teste de nivelamento. |
| **Aluno (6º ano)** | `pedro@aluno.demo` | Ainda não tem o consentimento do responsável e, por isso, o acesso está bloqueado. |
| **Aluno (9º ano)** | `rafa@aluno.demo` | Estuda de forma independente, sem vínculo com uma escola. |
| **Responsável** | `maria@familia.demo` | Responsável por Lucas e Bia; pode consultar relatórios e gerenciar autorizações. |
| **Responsável** | `joao@familia.demo` | Responsável por Pedro; pode conceder o consentimento pendente. |
| **Professora** | `prof.ana@escola.demo` | Gerencia as turmas 6º A e 7º B, as atividades e o painel de dificuldades. |
| **Gestão escolar** | `admin@escola.demo` | Gerencia turmas, professores e a distribuição dos alunos. |

---

## Arquitetura e Tecnologias

- **Front-end:** React 18, TypeScript, Vite e Tailwind CSS, com layout responsivo e abordagem *mobile-first*.
- **Back-end:** Python 3.12, FastAPI, SQLAlchemy 2 e Pydantic v2.
- **Banco de dados:** PostgreSQL 16.
- **Motor pedagógico:** implementação determinística de BKT (com quatro parâmetros), grafo de habilidades da BNCC, seleção adaptativa de questões, diagnóstico de pré-requisitos e validadores factuais para conteúdos e relatórios.
- **Integrações opcionais:** Evolution API para WhatsApp e provedores de LLM (`mock`, Google Gemini ou Anthropic Claude), configurados por variáveis de ambiente.

---

## Documentação Adicional

- [Contrato de Produto — Experiência WhatsApp](docs/contrato-produto-whatsapp.md)
- A especificação da arquitetura, as regras do motor adaptativo e as etapas da prova de conceito estão no documento de design (`docs.pdf`) e nos módulos de domínio em `backend/app/domain/`.
