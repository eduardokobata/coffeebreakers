Quero adicionar novas estatísticas e ferramentas de leitura à **interface e ao relatório da professora** no **Marco**, mantendo as skills de front-end do repositório, a identidade visual (**Azul Cobalto** e **Laranja Vibrante**), os temas claro e escuro, a exibição da **skin do boneco do Marco** de cada aluno na lista e o suporte a turmas de até **150 alunos**.

### 1. Estatísticas e Indicadores a Adicionar
Organize os novos indicadores de forma clara e útil para o dia a dia docente:
- **Diagnóstico e lacunas:**
  - **Gargalos recorrentes de pré-requisito:** quantos alunos apresentam dificuldade em tópicos avançados por causa de uma mesma base anterior (ex.: pré-requisitos entre capítulos/seções).
  - **Alunos em risco / domínio baixo sem reforço ativo:** estudantes com domínio baixo/intermediário que ainda não entraram em remediação, para permitir atuação preventiva.
  - **Persistência / repetição em um mesmo nó ou revisão:** identificação de alunos com muitas tentativas num mesmo conteúdo sem avançar.
- **Engajamento e ritmo da turma:**
  - **Inatividade por período:** contagem e destaque/filtro rápido de alunos há vários dias sem atividade (ex.: 3+ ou 5+ dias).
  - **Adesão às tarefas do professor:** taxa de conclusão das tarefas atribuídas pela professora e acompanhamento de entregas.
  - **Regularidade semanal:** distribuição de quantos alunos mantêm prática frequente ao longo da semana.
- **Leitura em escala (turmas até 150 alunos):**
  - **Dispersão por capítulo:** variação/faixa de domínio (mínimo, média e máximo) além da média simples por capítulo, evitando que médias altas escondam grupos com dificuldade.
  - **Concentração de lacunas por habilidade BNCC:** ordenação/agrupamento pelo volume e percentual da turma afetada em cada habilidade/código.
  - **Status de nivelamento / autorização:** visão rápida de quem já concluiu o nivelamento inicial ou está pendente de autorização/vinculação.

### 2. Organização na UI e no Relatório / PDF
- **No painel web da professora:** use cartões de resumo no topo, filtros rápidos e ordenação na tabela (ex.: ordenar por inatividade, nós em reforço ou menor domínio) em vez de encher cada linha com colunas em excesso. Mantenha a skin do Marco de cada aluno visível na lista.
- **No relatório / exportação PDF:** mantenha o resumo executivo direto e legível, destacando médias/dispersão por capítulo, principais lacunas com contagem e nomes/alunos afetados e alertas de inatividade/tarefas, preservando o aviso de privacidade.

### 3. Interface
- A interface está bem legal, mas ainda tem alguns aspectos genéricos com aparecia de IA, principalmente o que muda ao se colocar o dark mode. Faça leves mudanças aumentando a autoria do projeto. Use os conceitos das skills

### Como responder
1. Detalhe quais estatísticas foram adicionadas ao painel da professora e ao relatório/PDF.
2. Explique como a interface permanece limpa e escaneável mesmo com turmas maiores (até 150 alunos).
3. Liste os arquivos criados e alterados.