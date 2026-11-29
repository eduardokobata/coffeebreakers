# Contrato de produto — canal WhatsApp do aluno

**Status:** aprovado para a PoC · **Data:** 29 de novembro de 2026

Este documento substitui, para esta PoC, a hipótese anterior de que o WhatsApp enviaria somente relatórios e lembretes. Ele define o produto e o escopo da integração com a Evolution API.

## Decisão central

O **WhatsApp é o único canal de estudo do aluno**. A aplicação web continua sendo o canal de gestão e acompanhamento para responsável, professor, administrador escolar e revisor de conteúdo.

O WhatsApp não é um tutor de conversa livre. É uma experiência guiada: o aluno recebe uma atividade do motor pedagógico, responde a ela e avança pelo próximo passo definido pelo sistema.

## Papéis e canais

| Papel | Canal principal | Ações neste escopo |
|---|---|---|
| Aluno | WhatsApp | Vincular o número autorizado, fazer nivelamento, questões, revisões, tarefas e minijogos conversacionais. |
| Responsável | Web | Criar a conta, conceder/revogar consentimento, informar ou trocar o número, gerar o código de pareamento, desvincular e acompanhar o progresso. |
| Professor | Web | Criar e acompanhar tarefas, turmas e progresso. Não vê telefones de alunos. |
| Administrador escolar | Web | Gerir turmas, sem acesso a telefones. |
| Revisor | Web | Aprovar questões, conteúdos e minijogos. |

## Vinculação do número

O responsável informa o telefone do menor no painel web em formato internacional. Esse número só pode ser usado após o consentimento de estudo estar ativo.

1. O responsável gera um código de pareamento de uso único e com prazo curto.
2. A criança, **a partir do número previamente cadastrado**, inicia o contato e envia `VINCULAR <código>` ao bot.
3. O sistema só conclui a vinculação se código, consentimento e número de origem forem válidos.
4. O painel do responsável passa a mostrar que o WhatsApp está vinculado.

O sistema não inicia uma conversa automática com o menor. O responsável transmite o código à criança e ela toma a primeira ação no WhatsApp.

O código de pareamento não é uma sessão de login: ele expira, só pode ser usado uma vez e não pode ser armazenado em texto puro. Uma vinculação concluída deve ser comunicada ao responsável no painel.

## Experiência do aluno

Comandos iniciais previstos:

- `COMEÇAR`: retoma ou inicia o próximo passo pedagógico.
- `AJUDA`: mostra comandos e formato de resposta.
- `PARAR`: pausa a conversa, sem apagar o progresso.
- `STATUS`: mostra um resumo curto do progresso e a próxima ação disponível.

Para uma questão de múltipla escolha, o bot envia enunciado e alternativas identificadas por letras e números. O aluno responde `A`, `B`, `C`, `D` ou o número correspondente. O backend corrige usando exclusivamente as questões curadas, atualiza o domínio e então envia correção, explicação curta e a próxima atividade adequada.

O fluxo inclui nivelamento, questões regulares, sondagens de diagnóstico, seções de revisão e tarefas criadas pelo professor. As regras de BKT, pesos multi-habilidade, pré-requisitos, diagnóstico e consentimento permanecem as mesmas do produto atual; o WhatsApp apenas apresenta e coleta a interação.

Respostas inválidas não mudam progresso ou domínio. Eventos repetidos da plataforma de mensageria também não podem corrigir uma resposta duas vezes.

## Minijogos no WhatsApp

Os minijogos passam a ser conversacionais, sem depender de tela gráfica:

| Mecânica existente | Adaptação conversacional |
|---|---|
| Reta numérica | Escolher a posição numerada mais adequada. |
| Pares de memória | Escolher duas cartas numeradas por rodada. |
| Balança | Escolher o passo que mantém ou resolve a equação. |
| Chuva de respostas | Rodadas curtas de alternativas. |
| Palavra secreta | Enviar palpites e receber indicação de letras. |

As verificações continuam no servidor. O resultado de jogo conserva o peso reduzido no BKT e o desafio final continua sendo uma questão curada com atualização normal de domínio.

## Privacidade e controles

- O telefone é dado pessoal do aluno e fica sujeito ao consentimento do responsável.
- Telefone e identificador de conversa não aparecem para professor, administrador ou revisor.
- Mensagens de números sem vínculo ativo são ignoradas e não geram registro de JID ou conteúdo; isso inclui contatos particulares do número usado na demo.
- Revogar o consentimento bloqueia novas interações pelo bot e remove a vinculação ativa.
- O responsável pode desvincular ou substituir o número pelo painel.
- Conteúdo de mensagens não deve ser exposto em logs de aplicação; o armazenamento operacional deve ser o mínimo necessário para processar, auditar eventos e impedir duplicidade.
- Credenciais da Evolution API e segredos de webhook permanecem apenas em variáveis de ambiente, nunca em código ou documentação versionada.

Este contrato não substitui a revisão jurídica de privacidade e conformidade necessária antes de qualquer piloto com menores.

## Fora do escopo desta decisão

- Conversa livre com tutor por IA.
- Respostas abertas, imagens, áudio ou anexos enviados pelo aluno.
- Iniciar conversa proativamente com o menor.
- Expor relatórios detalhados, árvore BNCC ou painéis gráficos pelo WhatsApp.
- Reproduzir interfaces gráficas dos minijogos dentro do chat.
- Uso em produção com o número pessoal: ele é aceitável para a demo do hackathon; a estratégia de produção será definida separadamente.

## Implementação técnica

A PoC usa uma instância Evolution API isolada em Docker, com PostgreSQL e Redis próprios. O webhook recebe `MESSAGES_UPSERT`, valida segredo, instância, consentimento e vínculo antes de acionar o adaptador conversacional. Nenhuma regra pedagógica é duplicada no adaptador de WhatsApp.
