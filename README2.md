# Marco: App de Estudo Adaptativo (PoC)

Esta é a PoC do documento de design `docs.pdf`. É um app de estudo complementar para o **Ensino Fundamental II** (Matemática e Língua Portuguesa), construído sobre um grafo de habilidades da BNCC. O domínio de cada aluno é estimado por BKT, e um diagnóstico rastreia cada lacuna até o pré-requisito que de fato a causou.

> Status: **PoC completa (marcos 1 a 6)**. Os limites conhecidos estão no fim do arquivo.

## Decisão de produto: WhatsApp para o aluno

O próximo ciclo da PoC transfere a experiência do **aluno** para o WhatsApp: nivelamento, questões, revisão, tarefas e minijogos passam a ser conduzidos por conversa. Os painéis web permanecem para responsável, professor e equipe da escola.

O contrato aprovado — incluindo vinculação iniciada pela criança com código de uso único, número previamente informado pelo responsável, controles de consentimento e adaptação conversacional dos minijogos — está em [docs/contrato-produto-whatsapp.md](docs/contrato-produto-whatsapp.md).

### Webhook da Evolution API

O backend recebe o evento `MESSAGES_UPSERT` para confirmar `VINCULAR <código>`, iniciar o ciclo com `COMEÇAR` e corrigir alternativas `A`–`D`/`1`–`4`. Configure `EVOLUTION_BASE_URL`, `EVOLUTION_API_KEY`, `EVOLUTION_INSTANCE` e um `WHATSAPP_WEBHOOK_SECRET` em `.env`; então a URL da instância deve ser `https://<domínio>/api/whatsapp/webhook/<segredo>`. Não versionar essas credenciais. O adaptador registra IDs, estado conversacional e estados de envio, mas não armazena o texto bruto recebido.

Cada mensagem recebida gera no máximo uma resposta: o ID do provedor é a chave da auditoria (reentregas e entregas simultâneas viram `duplicado`), ecos das nossas próprias mensagens são ignorados e uma falha interna marca a mensagem como `erro` e responde 200 (com uma orientação genérica ao aluno), para a Evolution não reentregar o evento. A questão pendente é consumida na mesma transação que registra a resposta, e o seletor do canal evita reenviar uma das duas últimas questões respondidas quando há alternativa. Os logs (`app.whatsapp`) trazem só hash curto do ID, comando e template — nunca JID, telefone ou texto.

### Evolution API para desenvolvimento

1. Copie `.env.example` para `.env`, preencha uma chave forte em `EVOLUTION_API_KEY`, um segredo forte em `WHATSAPP_WEBHOOK_SECRET` e o nome desejado em `EVOLUTION_INSTANCE`.
2. Defina `EVOLUTION_BASE_URL=http://evolution:8080` e `EVOLUTION_WEBHOOK_URL=http://api:8000/api/whatsapp/webhook/<segredo>`: a Evolution e a API compartilham a rede do compose, então não é preciso túnel. (Use um túnel HTTPS só se a Evolution rodar fora deste compose.)
3. Rode `make up-whatsapp` (sobe `docker-compose.yml` + `docker-compose.whatsapp.yml`; funciona no `docker-compose` v1 e no `docker compose` v2). A Evolution API abre apenas em `http://localhost:8080`; o PostgreSQL e Redis dela usam volumes próprios e não compartilham o banco pedagógico.
4. Crie a instância e leia o QR Code pela documentação em `http://localhost:8080/docs`, usando o header `apikey` com `EVOLUTION_API_KEY`; conecte o seu número de demonstração.

O Compose limita os webhooks globais a `MESSAGES_UPSERT` e `CONNECTION_UPDATE`. `GET /api/health` informa apenas se a integração está configurada, sem expor URL, chave, instância ou segredo. Para a demo, use conta e dados sintéticos; uma conta pessoal não é o desenho de produção.

## Como rodar

Pré-requisito: Docker com Compose. Serve tanto `docker compose` (v2) quanto `docker-compose` (v1.25+); o Makefile detecta qual dos dois existe.

```bash
cp .env.example .env      # opcional; os padrões já funcionam (LLM_PROVIDER=mock)
make up                   # sobe postgres + api (8000) + web (5173); o seed é carregado sozinho se o banco estiver vazio
make seed                 # recria o banco com o seed completo (~10 s, inclui ~1.600 respostas simuladas)
make seed-light           # recria só com grafo, conteúdo e contas (sem histórico)
make test                 # pytest no container da API (unit + integração em SQLite em memória)
make test-pg              # a mesma suíte contra o Postgres (pega diferenças de tipos e chaves estrangeiras)
make web-build            # typecheck + build do front
make daily-reports        # lote diário do redator de relatórios (agendável em cron)
make smoke                # fluxo ponta a ponta contra a API no ar (depois de `make up`)
make down
```

- UI: http://localhost:5173
- API (Swagger): http://localhost:8000/docs · saúde: http://localhost:8000/api/health

Nada precisa ser instalado no host além do Docker. Node e Python rodam só dentro dos containers.

## Contas de exemplo (senha `demo123` para todas)

| E-mail | Papel | Para testar |
|---|---|---|
| `lucas@aluno.demo` | Aluno, 7º ano, turma 7º B | Histórico de 3 semanas; errou equações por causa de frações e tem uma **seção de revisão aberta** (frações → equações, entre capítulos) |
| `bia@aluno.demo` | Aluna, 6º ano | Conta nova com consentimento: começa pelo **nivelamento** |
| `pedro@aluno.demo` | Aluno, 6º ano | **Sem consentimento**: não estuda nem pode entrar em turma |
| `rafa@aluno.demo` | Aluno, 9º ano | Estuda **sozinho**, sem escola |
| `maria@familia.demo` | Responsável | Mãe de Lucas e Bia |
| `joao@familia.demo` | Responsável | Pai de Pedro: pode dar o consentimento |
| `rita@familia.demo` | Responsável | Mãe de Rafael |
| `prof.ana@escola.demo` | Professora | Turmas 6º A (10 alunos) e 7º B (8 alunos) com histórico simulado |
| `admin@escola.demo` | Equipe da escola | Gestão da escola em `/escola`: turmas (máximo de 20 alunos, sem códigos de entrada), alunos, professores e acompanhamento |

**Acesso rápido.** A tela de login mostra essas contas como "Acesso rápido", filtradas pelo cargo escolhido, sem senha na interface. `GET /api/auth/contas-demo` devolve a lista (nome, cargo e etiquetas, **nunca a senha**) e `POST /api/auth/acesso-rapido` (`{"email": ...}`) abre a sessão só para os e-mails dessa lista. Com `QUICK_LOGIN_ENABLED=false` (produção), a lista volta vazia, o endpoint responde 404 e o bloco some da tela. O login por e-mail e senha continua valendo para todas as contas.

### Cargos, cadastro e vínculos

A tela de acesso tem quatro cargos: **Aluno**, **Professor**, **Responsável** e **Equipe** (a equipe da escola, papel `admin_escola`). O antigo cargo de **revisor** foi incorporado ao professor: revisão de explicações, questões geradas, minijogos, pacotes e vínculos do grafo, métricas de engajamento (das turmas dele) e o lote de relatórios. A migração `20261129_03_revisor_para_professor` converte contas antigas de revisor em professor.

| Quem | Como a conta nasce | Regras |
|---|---|---|
| Responsável | `POST /api/auth/cadastro` com `role: "responsavel"` | Autoriza o uso (consentimento) e vincula o WhatsApp; não cria mais contas de filhos |
| Aluno | Pelo professor (`POST /api/professor/alunos`) ou por conta própria (`POST /api/auth/cadastro` com `role: "aluno"`, `grade` de 1 a 9 e `guardian_email`) | Sempre vinculado a um responsável **já cadastrado**; nasce sem consentimento e sem turma |
| Professor | Pela equipe (`POST /api/admin/professores`) | Entra na escola da equipe que o criou |
| Equipe | Provisionada pela plataforma (seed) | Sem cadastro aberto |

- **Data de nascimento:** obrigatória em toda criação de conta (`birth_date`, `AAAA-MM-DD`), nos três caminhos acima e em qualquer outro que use `services/accounts.py`. Responsável, professor e equipe precisam ter **18 anos ou mais** (`app/domain/age.py`); para o aluno só se confere se a data é plausível. A data aparece em Configurações como campo somente leitura e não há rota para editá-la. A migração `20261130_03_data_de_nascimento` cria a coluna e preenche só as contas demo (`*.demo`); contas reais antigas ficam sem data ("Não informada").
- **Turma:** só a escola aloca (`POST /api/admin/turmas/{id}/alunos`, por e-mail). Alunos criados pelo professor já pertencem à escola e aparecem em "sem turma"; alunos que criaram a conta sozinhos entram pela inclusão por e-mail.
- **Login com cargo:** `POST /api/auth/login` aceita `role`. Só depois da senha correta, um cargo diferente responde 409 `cargo_diferente` ("Esta conta é de Professor. Escolha Professor para entrar.").
- **Erros** têm código estável e mensagem em português: `nome_invalido`, `email_invalido`, `senha_fraca` (mínimo de 8 caracteres, com letras e números), `email_em_uso` (409), `ano_invalido`, `responsavel_invalido`, `responsavel_nao_encontrado`, `nascimento_invalido` e `menor_de_idade`.
- **Interface:** `/login` e `/cadastro` são abas da mesma tela, com o cargo em `?cargo=`. Professor e Equipe só têm a aba Entrar. Após entrar, o usuário volta à página protegida de onde veio (se for da área do seu cargo) ou vai para a inicial do cargo.

### Páginas abertas, tema e FAQ

- `/sobre` (Sobre nós) e `/faq` (Perguntas frequentes) são públicas. O Sobre nós tem três cenas em balões (`src/components/demos.tsx`), montadas com conteúdo real do app: a conversa do WhatsApp com as mensagens do bot, as lacunas do 7º B vistas pelo professor e os minijogos do aluno. **O FAQ vive em `frontend/src/data/faq.ts`**: lista tipada de seções e perguntas, separada da interface; incluir, editar ou remover uma pergunta não exige mexer no layout.
- **Tema claro/escuro:** botão no cabeçalho de todas as telas. Sem escolha salva, o app segue o sistema (e acompanha a mudança com a página aberta); a escolha fica em `localStorage` (`marco-tema`) e um script no `index.html` aplica o tema antes da primeira pintura. As cores são variáveis CSS (`--color-*` em `src/index.css`; as escalas do Tailwind usadas pelas telas antigas em `src/palette.css`), redefinidas em `:root[data-theme="dark"]`.
- **Logos:** `public/images/logo1.png` (horizontal: cabeçalhos e topo do acesso no celular) e `logo2.png` (empilhada: ícone de atalho), com variantes `-escuro` para o tema escuro (lettering claro, símbolo intacto). Os originais seguem em `images/`.
- **Fontes:** Gabarito (títulos) e Figtree (texto), empacotadas pelo app via `@fontsource-variable`, sem requisição a terceiros.

### Configurações e acessibilidade

- **Menu da conta** (avatar no cabeçalho de toda área logada): Configurações, Ajuda, Sobre nós e Sair.
- **`/configuracoes`**, para qualquer cargo: nome, e-mail e cargo aparecem **somente leitura** (não há edição); tema (claro, escuro ou do sistema, a mesma escolha do botão do cabeçalho); tamanho do texto (normal, grande, maior); leitura facilitada (mais espaço entre letras, palavras e linhas); alto contraste; e reduzir animações.
- As escolhas valem para o aparelho (`localStorage`: `marco-tema` e `marco-acessibilidade`), viram atributos no `<html>` (`data-font`, `data-spacing`, `data-contrast`, `data-motion`) lidos pelo `src/index.css`, e o script do `index.html` as aplica antes da primeira pintura. Os tamanhos de fonte do app são em `rem`, então a escala vale para todas as telas.

### Movimento

Tempos curtos e curvas sem rebote (`--m-*` e `--ease-*` em `src/index.css`): entrada única do título e dos blocos nas páginas abertas, grifo laranja traçado no título do acesso, troca de tela nas áreas logadas, menus que descem 6px, indicador de aba que cresce, barras de progresso que avançam por `transform`, botões que sobem 1px no hover (só com mouse) e afundam no clique, e cartões com link que sobem 2px. Nada aparece conforme a rolagem. Com `prefers-reduced-motion` ou "Reduzir animações", tudo fica parado (os jogos mantêm a própria mecânica, marcada com `data-game`). Uma rede de segurança em `src/main.tsx` conclui qualquer entrada que o navegador não tenha animado em 1,5 s, para o conteúdo nunca depender da animação.

## Seed (sintético, EF II)

- **Matemática.**
  - Estrutura: 5 capítulos (Unidades Temáticas), 15 seções e 25 habilidades com os códigos BNCC reais (EF06MA01 … EF09MA14). As descrições são resumidas.
  - Vínculos: 37 pré-requisitos, 14 entre capítulos (ex.: `EF06MA10` somar frações → `EF07MA18` equações, `EF07MA18` → `EF09MA14` Pitágoras).
- **Língua Portuguesa.**
  - Estrutura: 4 capítulos (Eixos), 7 seções (com o campo de atuação) e 16 habilidades (EF67LP…, EF69LP…, EF89LP…, EF06LP… a EF09LP…).
  - Vínculos: 17 pré-requisitos, 8 entre capítulos.
  - Todo o mapeamento está marcado como `a_validar`, como pede o documento.
- **Questões.**
  - 167 questões curadas, todas com fonte registrada ("Autoral (estilo SAEB/OBMEP/ENEM)" ou "Parceria editorial (simulada)"). Nenhuma é de uma prova real.
  - Cada nó tem ≥ 3 níveis de dificuldade, o que atende a regra de cobertura.
  - 20 questões são multi-habilidade, com pesos 2/1.
- **Conteúdo.** Cada nó tem:
  - uma explicação "padrão" aprovada;
  - um exemplo resolvido (Matemática);
  - um trecho do corpus de ancoragem.
  - Além disso, há variantes curta e aprofundada para alguns nós, incluindo itens "gerado por IA, pode conter erros" e "gerado por IA e validado" para os rótulos aparecerem.
- **Histórico.**
  - É simulado pelos **mesmos serviços** da API: nivelamento, BKT, seletor, diagnóstico e mantenedor do grafo.
  - Cada aluno sintético tem uma "habilidade verdadeira" por disciplina e alguns nós fracos.
  - O seed também grava instantâneos diários por capítulo, que alimentam as tendências dos relatórios.
- **Verificação.** `tests/unit/test_seed_quality.py` funciona como revisão automática do seed:
  - pesos válidos;
  - gabarito presente entre as opções;
  - cobertura de níveis por nó;
  - contas e ancoragem das explicações aprovadas;
  - vínculos entre capítulos nas duas disciplinas.

## API (marco 2)

| Rota | Quem | O quê |
|---|---|---|
| `POST /api/auth/login`, `GET /api/auth/me`, `POST /api/auth/logout` | todos | Sessão por token bearer |
| `GET /api/grafo/disciplinas`, `GET /api/grafo/{disciplina}/arvore`, `GET /api/grafo/nos/{código}` | logado | Grafo-base como árvores aninhadas; cada nó traz os pré-requisitos e marca os que vêm de outro capítulo |
| `GET /api/grafo/cobertura` | logado | Regra de cobertura (≥ 3 níveis de dificuldade por nó) |
| `GET /api/alunos/{id}/progresso` | o aluno, o responsável e professores das turmas dele | Camada pessoal: domínio, estado de cada nó e domínio por capítulo. **Exige consentimento** |
| `GET/POST /api/responsavel/filhos`, `POST/DELETE /api/responsavel/filhos/{id}/consentimento` | responsável | Cria a conta da criança sob a sua; dá ou revoga consentimento (revogar retira a criança das turmas) |
| `GET/PUT/DELETE /api/responsavel/filhos/{id}/whatsapp`, `POST …/whatsapp/pareamento` | responsável | Consulta, cadastra ou desvincula o número da criança; gera código temporário após consentimento. A criança confirma pelo bot com `VINCULAR <código>`. |
| `GET/POST /api/admin/turmas`, `POST /api/admin/turmas/{id}/alunos`, `DELETE …/alunos/{aluno}` | admin da escola | Monta as turmas por e-mail do aluno; bloqueia sem consentimento (403) e acima de 20 (409) |
| `GET /api/professor/turmas` | professor | Suas turmas |

Os erros seguem o formato `{"detail": {"code": "...", "message": "..."}}`. Exemplos de `code`: `consentimento_necessario`, `nao_e_responsavel`, `sem_acesso`, `matricula_invalida`.

## Ciclo do aluno (marco 3)

Abra http://localhost:5173 e entre com uma conta de aluno. A UI é mobile-first.

| Tela | O que mostra |
|---|---|
| **Início** | Nível e Chispas; um card de **revisão em andamento** com o caminho das bases até o nó original; o próximo passo recomendado; o **radar por capítulo** e a **barra de habilidades estilo RPG** (10 estágios, de Semente a Floresta antiga) para cada disciplina |
| **Trilhas** | Grafo exibido como árvores aninhadas (Capítulo > Seção > Nó), com estado, domínio, marca de "provisório (nivelamento)" e os pré-requisitos que vêm de **outro capítulo** |
| **Nó** | Estado, domínio com as marcas de 50% e 80%, explicação com seletor **curta/padrão/aprofundada**, **rótulo de confiança**, botão **Ouvir** (narração pela voz do navegador), **"Isto parece errado"**, exemplo resolvido e bases com o domínio do aluno |
| **Estudar** | Questão → correção → domínio antes/depois de cada habilidade marcada, Chispas ganhas, nós concluídos e liberados. Um erro dispara o **diagnóstico** (sondagens curtas) e depois a **seção de revisão** dentro do fluxo |
| **Nivelamento** | Completo (30–40 questões, configurável) ou **versão rápida de 10** para a demo |

Roteiro de demo:
1. **`lucas@aluno.demo`.** Ele já entra numa revisão aberta: comparar frações → somar frações → volta a equações do 1º grau (frações estão em outro capítulo).
2. **`bia@aluno.demo`.** Nivelamento rápido; depois a trilha aparece com nós provisoriamente concluídos.
3. **`pedro@aluno.demo`.** Tela de "peça autorização ao responsável"; nenhum dado é tratado.

### Regras do ciclo
- **Seletor.**
  - A ordem de prioridade é: sondagem do diagnóstico > passo da revisão > questão.
  - Sem um nó escolhido, a ordem é: nós em reforço > enfraquecendo > em andamento.
  - O nível da questão segue o domínio e se calibra pelas 3 últimas respostas no nó, preferindo questões inéditas.
  - A profundidade da explicação também segue o domínio: abaixo de 40% ou em reforço, aprofundada; abaixo de 70%, padrão; acima, curta.
- **Diagnóstico.**
  - Começa com um erro, ou com um domínio < 50% depois de um acerto, na habilidade de maior peso.
  - Não reabre para o mesmo nó dentro de 30 minutos, para não parecer prova.
  - Se não houver nada a investigar, não cria seção de revisão.
  - O estado é guardado e reconstruído por replay das sondagens.
- **Seção de revisão.** Cada passo traz uma explicação e uma questão fácil (nível 2). O passo termina com um acerto ou depois de 2 tentativas, e o último passo volta ao nó original.
- **Conteúdo gerado.**
  - É gerado uma vez por nó e variante e reaproveitado por todos os alunos.
  - Passa pela verificação de contas e ancoragem. Se falhar, fica guardado como `rejeitado`, com o motivo, e o aluno vê a variante aprovada.
- **LLM.** `app/llm/` define a interface; o padrão é `MockProvider` (determinístico, sem rede). O provedor real entra no marco 6.
- **Tira-dúvidas pós-erro.** Quando o aluno erra uma questão em Estudar, o retorno oferece uma conversa com o Marco (`POST /api/tutor`, agente `app/agents/tutor.py`).
  - Só abre para uma questão que o próprio aluno acabou de errar. A resposta dele vem do registro da tentativa, não do navegador.
  - O LLM (o mesmo provedor configurado em `LLM_PROVIDER`) recebe só a questão, a resolução aprovada e o conteúdo aprovado da habilidade, com regras de tom e de assunto para o Ensino Fundamental.
  - A resposta é conferida por código (contas, links/contatos, tamanho). Se o LLM falhar ou a conferência recusar, vale a explicação guiada montada só com o conteúdo aprovado.
  - No máximo `TUTOR_MAX_MESSAGES` (8) perguntas por questão. `TUTOR_ENABLED=false` desliga a rota (501).
- **Chispas** (no código, `xp`). +10 por acerto, +3 por esforço no erro e +50 por nó concluído, inclusive nas tarefas de casa. As Chispas **não** entram no domínio.

### API (marco 3)
| Rota | O quê |
|---|---|
| `GET /api/estudo/proximo[?no=]` | Próxima atividade: `questao`, `sondagem`, `revisao`, `retorno`, `bloqueado` (com as bases que faltam), `nivelamento_pendente` ou `fim` |
| `POST /api/estudo/responder` | `{question_id, response, context}` → correção, atualizações do BKT por habilidade, liberados/concluídos, Chispas (`xp_gained`), diagnóstico |
| `GET /api/estudo/revisao` | Diagnóstico ou seção de revisão em andamento |
| `GET /api/estudo/nos/{código}` | Página do nó para o aluno |
| `GET /api/conteudo/{código}/explicacao?variante=` | Explicação com rótulo (gera e verifica na primeira vez) |
| `POST /api/conteudo/sinalizar` | "Isto parece errado" |
| `POST /api/nivelamento/iniciar` · `GET /api/nivelamento/atual` · `POST /api/nivelamento/responder` | Nivelamento |
| `GET /api/alunos/{id}/painel` | Dados do radar, das barras RPG, do nível e da revisão (aluno, responsável, professor da turma) |
| `POST /api/tutor` | `{question_id, message, history, node_id?}` → resposta do tira-dúvidas sobre a questão que o aluno errou |

> Depois de atualizar o código de um marco para outro, rode `make seed`: o esquema é criado com `create_all`, sem migrações na PoC.

## Minijogos e gamificação (marco 4)

### Minijogos parametrizados
Os jogos são **modelos** (mecânicas), nunca código gerado. Cada variação é um conjunto de parâmetros gerado por código, com seed determinística, e só fica **jogável** depois de passar na autoverificação. As mecânicas se inspiram em gêneros conhecidos, sem nomes, personagens ou arte de terceiros.

| Jogo | Mecânica | Modos (habilidade) | Autoverificação |
|---|---|---|---|
| 📏 Reta numérica | precisão: soltar o número no ponto certo | frações (EF06MA08), decimais (EF06MA01), inteiros (EF07MA03) | rótulo = valor; tudo dentro da reta; números espaçados o bastante para não haver ambiguidade |
| 🃏 Pares de memória | virar cartas e achar pares | fração↔decimal (EF06MA08), equivalentes (EF06MA07), figuras de linguagem (EF67LP38) | pares iguais por `Fraction`; sem dois pares de mesmo valor; LP só com itens do banco curado |
| ⚖️ Balança | quebra-cabeça de equilíbrio | equação (EF07MA18), incógnita (EF07MA13) | `a·x + b = c` com solução inteira |
| 🌧️ Chuva de respostas | arcade: tocar só no que segue a regra | múltiplos (EF06MA05), frações > 1/2 (EF06MA07), verbos (EF06LP04), grafia (EF67LP32) | gabarito recalculado por código (Matemática) ou pelo banco curado (LP); ≥ 3 certos e ≥ 3 errados |
| 🔤 Palavra secreta | adivinhar com dicas por cor | ortografia (EF67LP32) | palavra do banco curado; **cada palpite é conferido no servidor** (a palavra nunca vai ao navegador) |

- **Domínio.**
  - O placar do jogo atualiza o BKT com **fator 0,2** (velocidade e reflexo são ruído) e conta como acerto a partir de 0,7.
  - Todo jogo termina num **desafio final**: uma questão do banco curado que conta normalmente.
  - Erros dentro dos jogos não abrem diagnóstico, para manter o clima de jogo.
- **Nível da variação.** Segue o domínio do aluno (< 40% → 1, < 70% → 2, senão 3).
- **Reaproveitamento.** O aluno recebe uma variação jogável que ainda não jogou. Se não houver, o código gera, verifica e guarda uma nova, que fica disponível para todos.
- **Rótulos.** O seed traz 39 variações aprovadas (pacote inicial). As geradas em execução aparecem como "Gerado por IA, pode conter erros" até a validação por um educador.
- **Gabarito.** O cliente recebe só a versão pública, e o placar é calculado no servidor.

### Gamificação
- **Chispas e nível.** Chispas por questão e tarefa (+10 acerto, +3 esforço, +50 por nó concluído) e por jogo (5 + 15 × placar); um nível a cada 250 Chispas.
- **Sequência diária.** Dias seguidos com atividade, no fuso de Brasília; segue viva até o fim do dia seguinte.
- **Conquistas.** 9 conquistas, entre elas: primeiro passo, trilha montada, detetive das bases (revisão concluída), 5 e 10 habilidades, primeiro jogo, 3 e 7 dias seguidos, e nível 3.
- **Foto de perfil: o Marcobô e suas skins.** A foto do aluno é sempre o Marcobô, o robozinho do Marco desenhado em SVG (`frontend/src/components/Marco.tsx`), numa das 8 skins, cada uma em versão padrão e feminina: Clássico (livre), Explorador (150 Chispas), Cientista (400), Astronauta (750), Karateca (1.250), Gamer (1.750), Detetive (2.500) e Músico (3.250). A **única forma de liberar skins é juntar Chispas**; as conquistas continuam, mas não liberam skins. O valor salvo é `<skin>-<p|f>` (`app/domain/gamification.py`, `SKINS`); o backend recusa qualquer outra coisa (emoji, URL, `data:`), então não há envio de foto própria. A migração `20261130_01_skins_do_marco` troca avatares antigos (emojis) pelo Marcobô Clássico.
- **Uso dos recursos.** Fica registrado em `EngagementEvent` (questão, minijogo, revisão, desbloqueio, sequência, avatar). `GET /api/metricas/engajamento`, para o professor (alunos das turmas dele) ou a equipe da escola (a escola toda), mostra:
  - popularidade por recurso;
  - **retenção semanal**;
  - partidas e placar médio por jogo;
  - quantas vezes cada conquista foi ganha.

  A resposta lembra que popularidade não mede aprendizagem.
- **Limites de uso** (ECA Digital), como ganchos **desligados por padrão**:
  - `DAILY_MINUTES_CAP` (teto diário: o estudo vira "pausa" e os jogos respondem 423);
  - `BREAK_REMINDER_MINUTES` (lembrete de pausa na UI).

  O tempo de uso é estimado pelos intervalos entre atividades, cada um limitado a 5 minutos.

### API (marco 4)
| Rota | O quê |
|---|---|
| `GET /api/minijogos` | Catálogo com disponibilidade (só abre o jogo de habilidade liberada) |
| `POST /api/minijogos/iniciar` | `{template_id, mode, node_id}` → partida com parâmetros públicos e rótulo |
| `POST /api/minijogos/{id}/palpite` | Palavra secreta: cores de cada letra |
| `POST /api/minijogos/{id}/finalizar` | Placar, Chispas, atualização com peso reduzido, desafio final e conquistas |
| `POST /api/minijogos/{id}/desafio` | Resposta do desafio final (BKT normal) |
| `GET /api/alunos/{id}/conquistas` · `PUT /api/alunos/eu/avatar` | Conquistas, sequência, skins do Marcobô (`skins`: liberada, Chispas e nível de cada uma) e troca da foto de perfil |
| `GET /api/estudo/limites` | Estado dos ganchos de limite |
| `GET /api/metricas/engajamento` | Métricas do piloto (professor ou equipe) |

## Professor, responsável e equipe da escola (marco 5)

### Professor (`prof.ana@escola.demo`)
- **Alunos:** cadastra alunos (vinculados a um responsável existente) e vê quem da escola ainda está sem turma.
- **Revisão de conteúdo:** tudo o que antes era do revisor (abaixo).
- **Painel da turma.**
  - Mapa de calor de alunos × capítulos, numa escala sequencial azul com legenda e linha de média.
  - Lacunas da turma em destaque: as dos diagnósticos dos últimos 30 dias e os nós em reforço, com os alunos afetados.
  - Para cada aluno: habilidades concluídas, nós em reforço, dias desde a última aula e revisão em andamento.
- **Tarefas de casa** (rótulo "Conteúdo do professor"):
  - **Formulário:** enunciado, alternativas, **gabarito do professor**, dificuldade e habilidades BNCC com **peso 1 ou 2**. Valida peso, gabarito entre as alternativas e uma disciplina por questão.
  - **Upload:** foto, PDF ou .txt → OCR (mock; para imagens devolve uma folha de exemplo e avisa que é simulação) → o LLM (mock) separa questões e alternativas **sem gabarito** → o professor confere, escolhe a habilidade e informa o gabarito.
  - Só recebem a tarefa alunos das turmas do professor **com consentimento**.
  - As respostas atualizam o BKT pelos pesos e podem abrir o diagnóstico e a seção de revisão, como no estudo. O aluno vê o gabarito só depois de responder.

### Responsável (`maria@familia.demo`, `joao@familia.demo`)
- Lista dos filhos com o **termo de autorização** (versão de demonstração), checkbox e autorizar/retirar com confirmação.
- Filhos aparecem na lista quando o professor os cadastra com o e-mail do responsável, ou quando o próprio aluno cria a conta informando esse e-mail.
- Progresso do filho em **linguagem simples**: revisão em andamento explicada sem alarme, radar e barras, e o significado dos rótulos de confiança. Os relatórios em texto chegam no marco 6.

### Equipe da escola (`admin@escola.demo`, área `/escola`)
- **Turmas:** professor de cada turma (trocável), ocupação de 20, alunos sem turma e autorizados para incluir com um clique, inclusão por e-mail e remoção. Cria turmas do 1º ao 9º ano.
- **Alunos:** todos os alunos da escola com responsável, autorização e turma; filtros "sem turma" e "sem autorização" e alocação direto na linha.
- **Professores:** lista com as turmas de cada um e cadastro de professor.
- **Acompanhamento:** retenção semanal, uso dos recursos e minijogos da escola.
- Bloqueia, com uma mensagem clara, aluno sem autorização do responsável (tente `pedro@aluno.demo`) e turma cheia (20).

### Revisão de conteúdo (professor, aba Revisão)
- **Fila.** Mostra explicações geradas não validadas e conteúdo sinalizado, os mais sinalizados e os mais usados primeiro.
  - **Validar** muda o rótulo para "Gerado por IA e validado por um profissional".
  - **Rejeitar** exige justificativa escrita; o aluno passa a ver a variante aprovada.
  - Conteúdo **aprovado não muda** durante a PoC: a sinalização é resolvida com uma nota.
  - Questões sinalizadas podem ser **suspensas**, o que as tira da seleção.
  - A fila também traz as variações de minijogo geradas em execução e os textos **reprovados na verificação automática**, com o motivo.
- **Pacotes.** Aprovação do pacote de conteúdo por habilidade (rejeitar exige justificativa), com cobertura de níveis, mapeamento a validar e sinalizações abertas.
- **Vínculos.** Mostra as propostas do **mantenedor do grafo** e do LLM (mock).
  - O mantenedor propõe quando, em 2 ou mais alunos, o diagnóstico só achou a lacuna 2 ou mais níveis abaixo.
  - O código descarta propostas que criariam ciclo, que ligariam disciplinas diferentes ou que repetiriam um caminho existente.
  - A decisão fica registrada, mas **nada é aplicado** ao grafo-base na PoC.
- **Métricas.** Retenção semanal, popularidade dos recursos e minijogos.

### API (marco 5)
| Rota | O quê |
|---|---|
| `GET/POST /api/professor/tarefas`, `GET /api/professor/tarefas/{id}` | Tarefas do professor (resultados por questão e aluno) |
| `POST /api/professor/tarefas/upload` | OCR + estruturação → rascunho sem gabarito |
| `GET /api/professor/turmas/{id}/painel` | Mapa de domínio, lacunas e tarefas da turma |
| `GET /api/aluno/tarefas`, `GET /api/aluno/tarefas/{id}`, `POST …/itens/{item}/responder` | Tarefas do aluno |
| `GET /api/responsavel/termos` | Termo de autorização (versão de demonstração) |
| `GET /api/revisao/fila` · `POST /api/revisao/conteudo/{id}/validar` · `…/rejeitar` · `POST /api/revisao/sinalizacoes/{id}/resolver` · `POST /api/revisao/questoes/{id}/suspender` · `POST /api/revisao/minijogos/{id}/decidir` | Fila de revisão |
| `GET /api/revisao/pacotes` · `POST /api/revisao/pacotes/{nó}/decidir` | Pacotes por nó |
| `GET /api/revisao/propostas` · `POST /api/revisao/propostas/gerar` · `POST /api/revisao/propostas/{id}/decidir` | Mantenedor do grafo |
| `POST /api/revisao/questoes/gerar` `{no, quantidade, dificuldade?}` · `GET /api/revisao/questoes/geradas[?status=]` · `POST /api/revisao/questoes/geradas/{id}/decidir` `{status: aprovado\|rejeitada, justificativa?}` | Rascunhos de questões gerados por LLM |

## Relatórios e provedor de LLM (marco 6)

### Redator de relatórios
Fluxo:
1. O código calcula os **fatos** a partir dos dados do aluno: domínio por capítulo, habilidades concluídas, respostas e acertos dos últimos 7 dias, dias desde a última atividade, lacunas abertas dos diagnósticos dos últimos 30 dias, tendências (só com dados mínimos), ponto forte, Chispas e nível.
2. O LLM redige uma visão para cada público:
   - **aluno:** curta e gentil;
   - **responsável:** história em linguagem simples;
   - **professor:** resumo com códigos BNCC.
3. O **validador factual** recusa números ou habilidades que não estejam nos fatos e linguagem alarmante. Nesse caso fica o texto padrão gerado por código (`template:fallback`) e o motivo é registrado.

Outras regras:
- Os textos não prometem ações que os dados não registram (há um teste para isso).
- Com menos de 5 respostas, o relatório diz que ainda há poucos dados, em vez de "analisar".
- **Lote diário:** `make daily-reports`, ou `python -m app.jobs.daily_reports` num cron. Gera um relatório por aluno, público e dia, de forma idempotente. O seed já roda o lote; `POST /api/relatorios/lote` permite ao professor ou à equipe rodá-lo na demo.
- **Sob demanda:** `GET /api/relatorios/{aluno}` devolve o relatório do dia, gerando-o se faltar; `POST …/gerar` atualiza. O servidor escolhe a visão pelo papel de quem pede: aluno → aluno, responsável → responsável, professor → professor. A equipe da escola não vê relatórios individuais.
- **PDF:**
  - `GET /api/relatorios/{aluno}/pdf` traz o texto, as barras por capítulo com as marcas de 50% e 80%, o radar, as bases em reforço e as tendências.
  - `GET /api/professor/turmas/{id}/relatorio.pdf` traz as médias, as lacunas da turma e a tabela de alunos.
  - Todo PDF leva um aviso de privacidade, e cada exportação fica registrada em `audit_logs`.
- **Na UI:** "Seu resumo" na tela inicial do aluno; relatório com "Atualizar" e "Baixar PDF" para o responsável e para o professor; PDF da turma no painel da turma.

### Provedor de LLM
- **`LLM_PROVIDER=mock`** (padrão): determinístico, sem rede e sem custo. Passa pelas mesmas verificações.
- **`LLM_PROVIDER=gemini`** + `GEMINI_API_KEY`: API REST do Google AI Studio via `httpx` (sem SDK a mais).
  - **Modelo:** `gemini-3.8-flash` por padrão (`LLM_MODEL` troca).
  - **Reservas:** se o modelo responder 429/5xx ou passar de `LLM_TIMEOUT_SECONDS` (40 s), tenta `GEMINI_FALLBACK_MODELS` em ordem (padrão `gemini-3.5-flash,gemini-3.5-flash-lite`). O modelo que respondeu fica registrado em "gerado por".
  - **Saídas estruturadas:** `responseJsonSchema`, com os mesmos schemas do provedor Anthropic. A chave vai no cabeçalho `x-goog-api-key`, nunca na URL.
  - **OCR:** com `OCR_PROVIDER=gemini` (ou `llm`), a visão do modelo lê fotos e PDFs.
- **`LLM_PROVIDER=anthropic`** + `ANTHROPIC_API_KEY`: usa o SDK oficial (`anthropic==2.13.0`).
  - **Modelo:** `claude-opus-5-5` por padrão (`LLM_MODEL` troca) e `effort` explícito por tarefa.
  - **Recusas:** fallback do servidor (`fallbacks: "default"`).
  - **Saídas estruturadas:** JSON schema para separar questões e propor vínculos; o schema de tarefas não tem campo de gabarito.
  - **OCR:** com `OCR_PROVIDER=anthropic`, a visão do modelo lê fotos e PDFs.
  - **Sem credencial:** a aplicação avisa no log e usa o mock.
- **Falhas** (rede, limite, recusa, resposta cortada ou JSON inválido) viram `LLMUnavailable`, e cada chamador tem uma alternativa segura:

  | Uso | Alternativa |
  |---|---|
  | Explicação | Variante aprovada (nada é guardado; tenta de novo depois) |
  | Relatório | Texto padrão gerado por código |
  | Upload | Só o texto lido, para o professor digitar as questões |
  | Propostas | Nenhuma nova |
  | Questões geradas | Nada é criado; a API responde 503 e o professor tenta de novo |

- **Onde entra o LLM** (o resto é código):
  - explicações, geradas uma vez por nó e variante;
  - relatórios;
  - estruturação de tarefas enviadas;
  - primeiras propostas de vínculos;
  - rascunhos de questões para a curadoria;
  - OCR.

### Geração de questões por LLM (curadoria)
O professor (Revisão, aba **Questões**) escolhe a habilidade, a quantidade (1 a `QUESTION_GEN_MAX`, padrão 5) e o nível, ou deixa o nível variado. O LLM recebe o texto aprovado, o exemplo resolvido, os termos do corpus e as questões que já existem no nó, e devolve enunciado, alternativas, **gabarito sugerido** e resolução.

- **Verificação por código** (`app/domain/question_check.py`):
  - formato: tipo, nível de 1 a 5, de 3 a 5 alternativas distintas e o gabarito exatamente igual a uma delas;
  - o gabarito numérico tem que ser legível pelo corretor;
  - toda conta `a op b = c` é refeita;
  - contas diretas no enunciado ("Quanto é 5/8 − 2/8?") são recalculadas e comparadas ao gabarito;
  - a resolução precisa chegar ao gabarito;
  - não pode repetir uma questão do banco.
- **Status:** quem passa na verificação fica `em_revisao`; quem falha fica `reprovada_verificacao`, com os motivos, e não pode ser aprovada.
- **Decisão do educador:** aprovar muda o status para `aprovado`. A questão entra na seleção e na cobertura com a origem "Gerado por IA (…) e validado por educador". Rejeitar exige justificativa.
- **Portão:** antes da aprovação nada chega ao aluno. A seleção e a cobertura só usam questões aprovadas, e a correção recusa rascunhos, mesmo com o id forjado. A origem e a revisão ficam na tabela `question_reviews`.

### Smoke test
`make up && make smoke` percorre a API no ar:
1. Cria uma criança nova sob uma responsável.
2. Bloqueio sem consentimento, consentimento e matrícula.
3. Nivelamento rápido e estudo.
4. Minijogo com desafio final.
5. Tarefa do professor com pesos 2/1.
6. Relatórios nas 3 visões e PDF.
7. Fila de revisão e métricas.
8. Retirada do consentimento (a criança sai da turma e os relatórios voltam a ser bloqueados).

O script não mexe nas contas da demo; só acrescenta a criança de teste, já sem consentimento no fim.

## Stack

| Camada | Escolha |
|---|---|
| API | FastAPI (Python 3.12), SQLAlchemy 2, Pydantic v2 |
| Banco | PostgreSQL 16 (testes de integração usam SQLite em memória) |
| Front | React 18 + Vite + TypeScript + Tailwind (mobile-first) |
| LLM / OCR | Interfaces isoladas com provedor `mock` determinístico (padrão) e provedor real opcional via env |

## Estrutura

```
backend/app/domain/   regras puras e determinísticas (sem banco, sem LLM)
  bkt.py               BKT 4 parâmetros + atualização ponderada multi-habilidade
  weights.py           pesos 1|2 por habilidade, normalização, ordem de investigação
  graph.py             Capítulo > Seção > Nó; pré-requisitos entre capítulos; sem vínculo entre disciplinas
  node_state.py        bloqueado / em_andamento / concluido / concluido_enfraquecendo / em_remediacao
  diagnosis.py         investigação de pré-requisitos passo a passo + seção de revisão
  placement.py         nivelamento adaptativo (30–40 questões) -> estimativas de baixa confiança
  selector.py          dificuldade alvo, variante de explicação, rótulos de confiança, cobertura
  consent.py           portão de consentimento, hierarquia responsável > aluno, turmas <= 20
  report_facts.py      fatos do relatório calculados por código
  report_templates.py  textos por público (aluno, responsável, professor)
  report_validator.py  bloqueia números/habilidades inventados e linguagem alarmante
  grounding.py         confere contas por código e ancoragem no corpus autorizado
backend/tests/unit/    testes das regras críticas
  answers.py           correção de respostas (numéricas por valor: "30" = "30,00", "−9" = "-9")
backend/app/models/   SQLAlchemy: contas e consentimento, turmas, grafo + propostas, conteúdo, estado do aluno
backend/app/services/ grafo (cache), acesso/consentimento, aprendizagem (BKT no banco, flags da camada pessoal)
backend/app/agents/   mantenedor do grafo (pesos pessoais dos vínculos)
backend/app/api/      rotas FastAPI
backend/app/seed/     seed de Matemática e Português, contas, simulação de histórico
backend/tests/integration/  API e serviços com SQLite em memória (com chaves estrangeiras ligadas)
backend/app/agents/   diagnostico.py, seletor.py (ciclo de estudo), mantenedor.py, tutor.py (tira-dúvidas pós-erro)
backend/app/llm/      interface de LLM + MockProvider
backend/app/domain/minigames/  modelos de jogo: gerar, autoverificar, versão pública, placar (+ bancos curados de LP)
frontend/src/         React: pages/aluno (Início, Trilhas, Nó, Estudar, Nivelamento), components (radar, barras, conteúdo, questão)
```

## Regras implementadas e decisões tomadas onde o documento deixava espaço

- **Atualização multi-habilidade.** `p_novo = p + w·(p_BKT − p)`, em que `w` é o peso normalizado da habilidade na questão (2 e 1 viram 2/3 e 1/3). Com uma habilidade só, `w = 1` e a fórmula vira o BKT clássico.
- **Erro em questão multi-habilidade.** A investigação começa pela habilidade de maior peso; em caso de empate, vale a ordem declarada.
- **Estados do nó.**
  - O nó é liberado quando todos os pré-requisitos chegam a ≥ 80%. A liberação é persistente e só volta a bloquear se algum pré-requisito cair abaixo de 50%.
  - `em_remediacao` (< 50%) exige evidência: o nó já foi concluído antes ou teve ≥ 3 tentativas. Um nó recém-aberto com domínio inicial baixo fica só `em_andamento`.
- **Diagnóstico.**
  - Testa primeiro os pré-requisitos diretos, em busca em largura, e desce só por onde eles falham.
  - Pula pré-requisitos com domínio ≥ 80%.
  - Tem limites de questões (6) e de profundidade (3), ambos configuráveis.
  - A ordem dos pré-requisitos usa os pesos da camada pessoal do aluno.
  - A seção de revisão percorre as lacunas em ordem topológica e termina no nó original.
- **Nivelamento.**
  - Usa prior neutro de 0,5: um acerto leva a ~82% (provisoriamente concluído) e um erro a ~11%.
  - A estimativa se propaga pelo grafo: quem domina um nó herda domínio nos pré-requisitos; quem não domina passa domínio baixo aos dependentes.
  - Todas as estimativas saem com confiança baixa e se corrigem 1,5× mais rápido nas 3 primeiras respostas reais.
- **Camada pessoal do grafo.** Quando o diagnóstico acha uma lacuna, o vínculo lacuna → nó ganha peso para aquele aluno, e da próxima vez esse pré-requisito é investigado primeiro. O grafo-base não muda.
- **Revogar o consentimento** tira a criança de todas as turmas, porque o professor passaria a ver dados sem consentimento.
- **Minijogos.** O resultado do jogo conta com fator 0,2. As questões embutidas no jogo contam normalmente.
- **Relatórios.**
  - Uma tendência só aparece com ≥ 5 respostas no capítulo nos últimos 7 dias e um instantâneo antigo para comparar.
  - O validador recusa números e códigos BNCC que não estejam nos fatos, além de termos alarmantes. Quando recusa, o texto cai para o template determinístico.

## Marcos

1. ✅ **Esqueleto + núcleo de domínio**
2. ✅ **Modelo de dados, seed rico (EF II), autenticação demo, APIs de grafo/consentimento/turmas**
3. ✅ **Ciclo do aluno: nivelamento, estudo → BKT → diagnóstico → revisão, conteúdo com rótulos; UI do aluno**
4. ✅ **Minijogos parametrizados + gamificação**
5. ✅ **Professor (tarefas, OCR mock, fila de revisão), equipe da escola, responsável, mantenedor do grafo**
6. ✅ **Relatórios (3 visões, lote diário, PDF), provedor LLM real opcional, smoke test ponta a ponta**

## Limites conhecidos da PoC
- **Provedor real.** O adaptador Anthropic foi testado com um cliente falso (formato das chamadas, recusas, erros, JSON). Sem uma chave no ambiente, **não houve chamada real à API**. Antes do piloto, rode o app com `LLM_PROVIDER=anthropic` e revise as saídas.
- **OCR.** O OCR do mock é simulado para imagens (devolve uma folha de exemplo, e a UI avisa).
- **Conteúdo.**
  - Questões, explicações e bancos de minijogos são **sintéticos**.
  - Os códigos BNCC são reais, mas as descrições são resumidas e os vínculos são uma proposta.
  - O mapeamento de Língua Portuguesa está marcado como "a validar".
  - Tudo isso precisa de validação por educadores.
- **Infraestrutura.**
  - As migrações são incrementais e leves, executadas junto com `create_all`; para produção será necessário adotar uma ferramenta de migração versionada.
  - A autenticação é de demonstração (token opaco, senha única `demo123` no seed).
  - O fuso é fixo (Brasília) para sequências e relatórios.
- **Pendências do design:**
  - privacidade e conformidade completas (os termos são de demonstração; precisa de revisão jurídica: LGPD art. 14 e ECA Digital);
  - validação manual da integração WhatsApp/Evolution API com QR Code, túnel HTTPS e conta sintética, conforme o [contrato de produto](docs/contrato-produto-whatsapp.md);
  - modo offline;
  - tutor por conversa livre (o tira-dúvidas atual só fala da questão que o aluno errou);
  - esquecimento no BKT;
  - medida externa de aprendizagem.
- **Parâmetros a calibrar no piloto:** limiares de dados mínimos (5 respostas para análise, 5 por capítulo para tendência) e o limite do diagnóstico (6 questões, profundidade 3).
