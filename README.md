<div align="center">
  <img src="images/logo1_transparent.png" alt="Logo Marco" width="260" />

  <h1>Marco</h1>
  <p><strong>Aprenda no seu ritmo, um marco de cada vez.</strong></p>
  <p>
    Plataforma de estudo adaptativo para o <strong>Ensino Fundamental (Matemática e Língua Portuguesa)</strong>, conectando alunos, responsáveis, professores e escolas através da BNCC, inteligência pedagógica e acompanhamento diário.
  </p>
</div>

---

## Sobre o Projeto

O **Marco** nasceu para aproximar o conteúdo escolar da rotina real dos estudantes, combinando **grafos de conhecimento alinhados à BNCC** com acompanhamento transparente para toda a comunidade escolar.

Em vez de apenas apontar erros ou depender apenas de dificuldade genérica, a plataforma estima o domínio real do aluno em cada habilidade (*Bayesian Knowledge Tracing* — BKT) e realiza um **diagnóstico ativo** que rastreia dificuldades até o pré-requisito que de fato gerou a lacuna — criando seções de revisão personalizadas antes que o aluno avance.

Ao mesmo tempo, o Marco funciona como um elo próximo entre **estudante, família e escola**: o aluno pode estudar tanto pela interface web quanto diretamente pelo **WhatsApp**, enquanto responsáveis, professores e gestores acompanham o progresso de forma clara, segura e acionável.

---

## Como o Marco Funciona: Grafos de Conhecimento & IA Contida

### Grafos de Conhecimento (BNCC)

O núcleo pedagógico do Marco é estruturado como uma rede de habilidades por disciplina (Matemática e Língua Portuguesa), exibida na interface em árvores aninhadas de três níveis: **Capítulo (Unidade Temática / Eixo) → Seção (Objeto de Conhecimento) → Nó (Habilidade BNCC)**.

* **Pré-requisitos entre capítulos:** como a BNCC organiza habilidades por ano e tema sem explicitar dependências, o grafo adiciona arestas direcionadas do pré-requisito para o conteúdo dependente — inclusive cruzando capítulos da mesma disciplina (por exemplo, *Somar e subtrair frações* em Números como pré-requisito para *Resolver equações do 1º grau* em Álgebra).
* **Grafo-base compartilhado + camada pessoal:** todos os estudantes partem de um grafo-base comum (cujos vínculos passam por validação de educadores), mas cada aluno possui uma **camada pessoal** que ajusta pesos e ordem de investigação dos pré-requisitos conforme seu histórico real de erros e acertos.
* **Rastreamento de domínio (BKT) e diagnóstico ativo:** cada nó possui uma probabilidade contínua de domínio (`>= 80%` concluído; `< 50%` entra em remediação). Quando o aluno erra ou cai abaixo de `50%`, o motor de diagnóstico percorre os pré-requisitos diretos até encontrar a lacuna raiz e insere uma curta **seção de revisão** no fluxo de estudo, subindo de volta até o tema original.

### Uso de LLMs (Fora do Caminho Crítico e com Verificação)

Para garantir velocidade, previsibilidade pedagógica e baixo custo operacional, o Marco mantém modelos de linguagem (**LLMs**) **fora do caminho crítico de decisão**: atualização de BKT, percurso no grafo, seleção de questões e correção de respostas rodam 100% em código determinístico.

Os LLMs atuam de forma pontual, auditável e com *guardrails* rigorosos:

* **Explicações em múltiplas profundidades:** geração de explicações (*curta*, *padrão* ou *aprofundada*) e narração em áudio. Cada variante é gerada **uma única vez por nó** e reaproveitada para todos os alunos, passando por verificação automática de contas e ancoragem em material de referência antes de ser exibida.
* **Curadoria e grafo:** apoio na classificação inicial de questões e na proposição de novos vínculos de pré-requisito ou rascunhos de questões — sempre sujeitos à validação humana de educadores (a IA nunca publica gabaritos oficiais sem revisão).
* **Relatórios pedagógicos factuais:** redação diária em lote de resumos adaptados a cada público (tom gentil para o aluno, linguagem simples para o responsável e códigos BNCC para o professor) a partir de fatos estritamente calculados por código, com validador que bloqueia números inventados ou linguagem alarmante.
* **Digitalização de tarefas do professor:** extração e estruturação (OCR + LLM) de enunciados enviados por foto ou PDF, deixando a conferência e o gabarito sob controle do professor.
* **Rótulos de confiança e *fallbacks* seguros:** todo conteúdo gerado exibe sua procedência (*Aprovado*, *Gerado por IA e validado por um profissional*, *Gerado por IA, pode conter erros* ou *Conteúdo do professor*). Se uma verificação ou chamada de API falhar, o sistema recorre automaticamente à versão aprovada ou a *templates* determinísticos.

---

## Funcionalidades Principais

### Para o Aluno
* **Estudo Adaptativo & Diagnóstico de Lacunas:** questões calibradas ao nível atual de domínio; ao identificar dificuldade, o sistema investiga pré-requisitos (inclusive de capítulos anteriores) e monta uma trilha de revisão sob medida.
* **Nivelamento Inteligente:** avaliação inicial adaptativa (versão completa ou rápida) que propaga estimativas pelo grafo de habilidades da BNCC.
* **Explicações em Múltiplos Níveis:** conteúdos em versões *curta*, *padrão* ou *aprofundada*, com exemplos resolvidos, narração por voz no navegador e selos de curadoria/confiança.
* **Estudo pelo WhatsApp:** integração conversacional para vinculação segura de conta, nivelamento, resolução de questões, revisões e desafios diários direto no celular.
* **Minijogos Educativos & Gamificação:** jogos parametrizados com autoverificação (*Reta Numérica*, *Pares de Memória*, *Balança*, *Chuva de Respostas* e *Palavra Secreta*), sistema de XP, ofensiva diária, conquistas e avatares desbloqueáveis.

### Para Responsáveis
* **Controle de Consentimento (LGPD / ECA Digital):** gerenciamento explícito de autorização para tratamento de dados e participação em turmas escolares.
* **Acompanhamento em Linguagem Simples:** visualização clara do progresso por capítulo, revisões em andamento, relatórios periódicos e exportação em PDF sem jargões técnicos.
* **Pareamento Seguro com WhatsApp:** geração de códigos temporários de uso único para vincular o número do filho ao bot educativo.

### Para Professores
* **Painel Diagnóstico da Turma:** mapa de calor de domínio por capítulo, alertas de lacunas coletivas e acompanhamento individual de engajamento.
* **Criação e Digitalização de Tarefas:** cadastro manual de atividades com pesos por habilidade BNCC ou envio de foto/PDF com extração automática de enunciados (OCR + estruturação).
* **Curadoria e Revisão Pedagógica:** validação de explicações, questões geradas e propostas de novos vínculos entre habilidades.

### Para Gestores Escolares
* **Gestão de Turmas:** organização de turmas, vínculo de professores e alocação de alunos respeitando regras de consentimento e capacidade.
* **Relatórios e Métricas:** visão consolidada de retenção, uso de recursos e relatórios exportáveis em PDF com trilha de auditoria.

---

## Como Rodar o Projeto

### Pré-requisitos
* **Docker** e **Docker Compose** (v1.25+ ou v2).

> Não é necessário instalar Python ou Node.js localmente — toda a aplicação roda em containers.

### 1. Subir a aplicação (Web + API + Banco)

```bash
# 1. Crie o arquivo de ambiente (opcional — os padrões já funcionam em modo local/mock)
cp .env.example .env

# 2. Suba PostgreSQL, API (FastAPI) e Front-end (React/Vite)
make up
```

Na primeira execução, o banco de dados é populado automaticamente com o **seed completo** (grafo BNCC de Matemática e Língua Portuguesa, questões curadas, contas de demonstração e histórico simulado).

### 2. Acessar os serviços

* **Aplicação Web:** http://localhost:5173
* **Documentação da API (Swagger):** http://localhost:8000/docs
* **Health Check:** http://localhost:8000/api/health

### 3. Comandos úteis do dia a dia

```bash
make seed           # Recria o banco com o seed completo (~10s, inclui histórico simulado)
make seed-light     # Recria o banco apenas com grafo, conteúdo e contas (sem histórico)
make test           # Executa a suíte de testes unitários e de integração (SQLite)
make test-pg        # Executa os testes diretamente contra o PostgreSQL
make web-build      # Roda typecheck e build de produção do front-end
make daily-reports  # Gera o lote diário de relatórios pedagógicos
make smoke          # Executa teste ponta a ponta na API em execução
make down           # Encerra os containers
```

### 4. Rodar com integração WhatsApp (Evolution API) — Opcional

1. No `.env`, configure `EVOLUTION_API_KEY`, `WHATSAPP_WEBHOOK_SECRET` e `EVOLUTION_INSTANCE`.
2. Defina `EVOLUTION_BASE_URL=http://evolution:8080` e `EVOLUTION_WEBHOOK_URL=http://api:8000/api/whatsapp/webhook/<segredo>`.
3. Suba os serviços com suporte ao WhatsApp:
   ```bash
   make up-whatsapp
   ```
4. Acesse http://localhost:8080/docs usando o header `apikey` para criar a instância e ler o QR Code com um número de teste.

---

## Contas de Demonstração

Todas as contas abaixo já vêm configuradas no seed com a senha **`demo123`** (e também podem ser acessadas com um clique na tela de login):

| Perfil | E-mail | Cenário de Teste |
| :--- | :--- | :--- |
| **Aluno (7º ano)** | `lucas@aluno.demo` | Possui histórico de 3 semanas e uma revisão aberta (frações $\rightarrow$ equações) |
| **Aluna (6º ano)** | `bia@aluno.demo` | Conta nova com consentimento ativo; inicia pelo teste de nivelamento |
| **Aluno (6º ano)** | `pedro@aluno.demo` | Conta sem consentimento do responsável (acesso bloqueado até autorização) |
| **Aluno (9º ano)** | `rafa@aluno.demo` | Estuda de forma independente (sem vínculo escolar) |
| **Responsável** | `maria@familia.demo` | Mãe de Lucas e Bia; visualiza relatórios e gerencia autorizações |
| **Responsável** | `joao@familia.demo` | Pai de Pedro; pode conceder o consentimento pendente |
| **Professora** | `prof.ana@escola.demo` | Gerencia turmas (6º A e 7º B), tarefas e painel de lacunas |
| **Gestão Escolar** | `admin@escola.demo` | Administra turmas, professores e enturmação de alunos |

---

## Arquitetura e Stack Tecnológica

* **Front-end:** React 18, TypeScript, Vite e Tailwind CSS (design responsivo *mobile-first*).
* **Back-end:** Python 3.12, FastAPI, SQLAlchemy 2 e Pydantic v2.
* **Banco de Dados:** PostgreSQL 16.
* **Motor Pedagógico:** Implementação determinística de BKT (4 parâmetros), grafo de habilidades BNCC, seletor adaptativo, diagnóstico de pré-requisitos e validadores factuais para geração de conteúdo e relatórios.
* **Integrações Opcionais:** Evolution API (WhatsApp) e provedores de LLM (`mock`, Google Gemini ou Anthropic Claude) configuráveis via variáveis de ambiente.

---

## Documentação Adicional

* [Contrato de Produto — Experiência WhatsApp](docs/contrato-produto-whatsapp.md)
* Especificação completa de arquitetura, regras do motor adaptativo e marcos da PoC disponíveis no documento de design (`docs.pdf`) e nos módulos de domínio em `backend/app/domain/`.