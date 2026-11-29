Implemente a PoC do **App de Estudo Adaptativo baseado na BNCC** conforme o documento de design fornecido.

Antes de escrever o código da aplicação, faça uma inspeção completa do documento, proponha a arquitetura e a stack técnica mais pragmática para uma hackathon (com setup local simples, banco de dados, seed realista e UI funcional) e aguarde minha confirmação — **ou**, se eu disser para seguir direto, execute em marcos incrementais bem testados.

### Resumo obrigatório das regras e do escopo da PoC

1. **Escopo & Fora do Escopo**
   - **Foco da PoC**: Matemática e Língua Portuguesa para **Ensino Fundamental II** (com estrutura modelada para evoluir para EF I e Ensino Médio).
   - **Fora do escopo**: chatbot/tutor de conversa livre (manter apenas ponto de entrada/gancho arquitetural futuro), atividades ao vivo em sala, modo offline/IA on-device, modelo de esquecimento temporal ativo na fórmula, privacidade/jurídico completos (mas modelar hierarquia de contas e consentimento desde o início).

2. **Usuários, Hierarquia e Consentimento**
   - Papéis: **Aluno** (pode estudar de forma independente, sem escola/professor), **Responsável** (pai/mãe/responsável), **Professor** e **Administrador da Escola**.
   - **Portão de consentimento**: conta do responsável fica acima da conta da criança (mesmo em adoção escolar). Sem consentimento registrado, os dados da criança não devem ser tratados nem adicionados a turmas (sem códigos de entrada; admin adiciona à lista; turmas começam com até 20 alunos).
   - Use apenas dados sintéticos/seed na PoC.

3. **Grafo de Conhecimento (BNCC)**
   - Grafos separados por disciplina (`Matemática` e `Língua Portuguesa`), com 3 níveis: **Capítulo** -> **Seção** -> **Nó** (habilidades BNCC, ex.: `EF06MA01`, `EF69LP01`), exibidos como árvores aninhadas, mas permitindo **pré-requisitos entre nós de capítulos/seções diferentes** dentro da mesma disciplina (sem vínculos entre disciplinas na PoC).
   - **Grafo-base compartilhado** (fixo na PoC, com fluxo/estrutura para propostas de alteração/validação por educadores) + **camada pessoal por aluno** (pesos de vínculos, ordem, pontos fortes).

4. **Modelo do Aluno (BKT) e Estados do Nó**
   - Domínio estimado por **Rastreamento Bayesiano de Conhecimento (BKT)** por aluno e por nó (parâmetros iniciais configuráveis/seed, com suporte a estimativas de baixa confiança vindas do nivelamento).
   - **Limite de aprovação**: `>= 80%` conclui/libera próximos nós.
   - **Limite de remediação**: `< 50%` dispara remediação/diagnóstico.
   - **Estados do nó**: `bloqueado`, `em_andamento`, `concluido` (>= 80%), `concluido_enfraquecendo` (entre 50% e 80% após já ter sido concluído; próximos nós só rebloqueiam se pré-requisito cair abaixo de 50%), `em_remediacao` (< 50%).
   - **Questões multi-habilidade**: cada questão pode associar habilidades com pesos `1` ou `2` (normalizados por questão, ex.: `2` e `1` -> `2/3` e `1/3`). Em erro, investigar pela habilidade de maior peso primeiro.

5. **Teste de Nivelamento, Diagnóstico e Conteúdo**
   - **Nivelamento (cold start)**: avaliação inicial (ex.: configurável entre 30 e 40 questões no modelo/seed, com fluxo completo e rápido de testar na PoC) começando no ano escolar do aluno, preenchendo domínio inicial (`>= 80%` marcado como provisoriamente concluído, refinado pelas aulas reais).
   - **Diagnóstico & Remediação**: erro ou domínio `< 50%` aciona investigação começando pelos pré-requisitos diretos e descendo apenas onde falham (com limite máximo de questões por diagnóstico e pulando pré-requisitos já com domínio alto), inserindo uma **seção curta de revisão** dentro do fluxo e subindo de volta pelos pré-requisitos até o nó original.
   - **Conteúdo e Rótulos de Confiança**: questões vêm de banco curado (nunca geradas/gabaritadas por LLM em runtime; com meta de cobertura por níveis de dificuldade 3–5 e calibração). Conteúdo gerado (explicações em variantes curta/padrão/aprofundada, áudio, variações de minijogos parametrizados) deve ser reaproveitável, passar por verificação/ancoragem (com fallback seguro para variante aprovada) e exibir **rótulo de confiança** (`Aprovado`, `Gerado por IA, pode conter erros`, `Gerado por IA e validado por um profissional`, `Conteúdo do professor`), além de botão/ação de sinalizar problema ("isto parece errado") e fila de revisão.

6. **Agentes (Código vs. LLM)**
   - Mantenha a maior parte da lógica em **código determinístico** (BKT, percurso de diagnóstico, seleção base, pesos) e isole o uso de LLM/OCR em interfaces/serviços bem definidos (com adaptador mock/stub funcional sem exigir chave paga para rodar localmente, além de suporte a provedor real via variável de ambiente):
     - **Diagnóstico** (código)
     - **Seletor de conteúdo** (código + geração/seleção de variantes e minijogos parametrizados)
     - **Mantenedor do grafo** (código + propostas/pesos)
     - **Redator de relatórios** (geração diária/sob demanda em lote baseada estritamente nos fatos/dados do aluno, sem inventar afirmações, com visões adaptadas para Aluno, Responsável e Professor + exportação de relatório).

7. **Experiência de Professor, Responsável e Minijogos**
   - **Professor**: cria/atribui tarefas de casa (por formulário com habilidade e peso `1` ou `2`, ou upload/OCR simulado/real com confirmação de gabarito pelo professor) para turmas (até 20 alunos) ou alunos específicos; visualiza progresso/lacunas da turma.
   - **Responsável**: consome relatórios visuais em linguagem simples e acolhedora sobre o filho.
   - **Aluno**: navega nas árvores BNCC, faz nivelamento, responde questões, passa por seções de revisão, joga **minijogos parametrizados** (com autoverificação e mecânicas inspiradas em jogos populares sem copiar nomes/artes/PI, com ganchos preparados para limites de tempo/pausas) e vê barra estilo RPG + gráfico de radar por capítulo.

### Como quero que você trabalhe
- Crie um repositório organizado com testes unitários para as regras críticas (BKT, pesos multi-habilidade, estados do nó, percurso de diagnóstico com pré-requisitos inter-capítulos, portão de consentimento e geração de relatórios factuais).
- Inclua um **seed rico e realista** de Matemática e Língua Portuguesa (EF II) com nós, pré-requisitos (inclusive entre capítulos), questões com pesos/dificuldades, variantes de explicação, minijogos parametrizados e contas de exemplo (responsável, aluno com/sem consentimento, professor, admin) para eu testar todos os fluxos na UI/API.
- Ao final de cada etapa, explique o que foi criado e como rodar/testar.


NÃO ASSUMA NENHUMA AUTORIA POR COMMIT