/**
 * Perguntas frequentes do Marco.
 *
 * Para editar: mude o texto aqui; a página /faq se monta sozinha a partir desta lista.
 * - Para incluir uma pergunta, adicione um item em `items` da seção certa (o `id` vira a âncora
 *   do link, ex.: /faq#vincular-whatsapp; use letras minúsculas e hífens, sem repetir).
 * - `answer` é uma lista de parágrafos. `list` (opcional) mostra termos com explicação,
 *   como os comandos do WhatsApp.
 * - Para criar uma seção nova, adicione um objeto em FAQ com `id`, `title` e `items`.
 */

export interface FaqTerm {
  term: string;
  text: string;
}

export interface FaqItem {
  id: string;
  question: string;
  answer: string[];
  list?: FaqTerm[];
}

export interface FaqSection {
  id: string;
  title: string;
  items: FaqItem[];
}

export const FAQ: FaqSection[] = [
  {
    id: "o-marco",
    title: "O Marco",
    items: [
      {
        id: "o-que-e",
        question: "O que é o Marco?",
        answer: [
          "Um app de estudo de Matemática e Língua Portuguesa para o Ensino Fundamental. O aluno resolve questões que se ajustam ao que ele já domina, e responsável, professores e escola acompanham o progresso.",
        ],
      },
      {
        id: "anos",
        question: "Para quais anos o Marco serve?",
        answer: [
          "Para o Ensino Fundamental I e II, do 1º ao 9º ano.",
          "Hoje, o banco de questões cobre as habilidades da BNCC do 6º ao 9º ano. Alunos dos anos iniciais começam pelas habilidades mais próximas do seu ano.",
        ],
      },
      {
        id: "proxima-questao",
        question: "Como o Marco escolhe a próxima questão?",
        answer: [
          "Cada resposta atualiza a estimativa de domínio de cada habilidade. Quando o aluno erra, o Marco verifica se a dificuldade vem de uma base anterior (por exemplo, frações antes de equações) e abre uma revisão dessa base antes de seguir.",
        ],
      },
      {
        id: "nivelamento",
        question: "O que é o teste de nivelamento?",
        answer: [
          "Um teste curto no primeiro acesso, que estima o que o aluno já sabe e monta a trilha inicial. Ele não vale nota.",
        ],
      },
    ],
  },
  {
    id: "marco-e-chispas",
    title: "O Marco, as Chispas e as skins",
    items: [
      {
        id: "quem-e-o-marco",
        question: "Quem é o Marco?",
        answer: [
          "É o robozinho que acompanha o aluno no app e no WhatsApp: cabeça azul, antena com bandeirinha laranja e uma curiosidade que não desliga. Ele comemora os acertos, avisa quando vale revisar uma base e troca de roupa conforme o aluno avança.",
        ],
      },
      {
        id: "chispas",
        question: "O que são as Chispas?",
        answer: [
          "São os pontos do Marco. O aluno ganha Chispas respondendo questões (mais quando acerta), fazendo as tarefas de casa, terminando minijogos e concluindo habilidades. A cada 250 Chispas, o nível sobe.",
          "As Chispas animam a jornada, mas não mudam o domínio das habilidades: o domínio só cresce com as respostas certas.",
        ],
      },
      {
        id: "skins",
        question: "Como ganho novas skins do Marco?",
        answer: [
          "A única forma de ganhar mais skins é fazendo as tarefas e ganhando mais Chispas. Cada skin abre num total de Chispas, e cada uma tem dois desenhos para escolher.",
        ],
        list: [
          { term: "Marco Clássico", text: "desde o primeiro dia" },
          { term: "Marco Explorador", text: "150 Chispas" },
          { term: "Marco Cientista", text: "400 Chispas" },
          { term: "Marco Astronauta", text: "750 Chispas" },
          { term: "Marco Karateca", text: "1.250 Chispas" },
          { term: "Marco Gamer", text: "1.750 Chispas" },
          { term: "Marco Detetive", text: "2.500 Chispas" },
          { term: "Marco Músico", text: "3.250 Chispas" },
        ],
      },
      {
        id: "foto-propria",
        question: "Posso usar uma foto minha no perfil?",
        answer: [
          "Não. A foto de perfil do aluno é sempre o Marco com uma das skins. Não dá para enviar arquivo, usar a câmera nem colar link de imagem, e assim nenhuma criança precisa mostrar o rosto no app.",
        ],
      },
    ],
  },
  {
    id: "whatsapp",
    title: "Estudo pelo WhatsApp",
    items: [
      {
        id: "como-funciona-whatsapp",
        question: "Como funciona o estudo pelo WhatsApp?",
        answer: [
          "O aluno envia COMEÇAR e recebe uma questão de múltipla escolha. Responde com a letra, recebe a correção na hora e, logo depois, a próxima atividade.",
        ],
      },
      {
        id: "vincular-whatsapp",
        question: "Como vincular o WhatsApp do aluno?",
        answer: [
          "O responsável informa o número do aluno no painel e gera um código de uso único. O aluno envia VINCULAR seguido do código para o número do Marco. O vínculo só funciona com a autorização do responsável ativa.",
        ],
      },
      {
        id: "comandos",
        question: "Quais mensagens o aluno pode enviar?",
        answer: ["O Marco entende estas palavras, com ou sem acento e em maiúsculas ou minúsculas:"],
        list: [
          { term: "COMEÇAR", text: "recebe a próxima atividade ou retoma a que ficou pausada" },
          { term: "A, B, C ou D", text: "responde a questão (1, 2, 3 e 4 também valem)" },
          { term: "STATUS", text: "mostra se há uma atividade esperando resposta" },
          { term: "PARAR", text: "pausa o estudo sem perder a questão em andamento" },
          { term: "JOGOS e JOGAR", text: "lista e abre os minijogos liberados" },
          { term: "AJUDA", text: "repete estas instruções" },
        ],
      },
      {
        id: "mensagens-guardadas",
        question: "O Marco guarda as mensagens do aluno?",
        answer: [
          "Não guardamos o texto das mensagens. Ficam registrados o identificador da mensagem, o comando reconhecido e o resultado da atividade.",
        ],
      },
    ],
  },
  {
    id: "contas",
    title: "Contas e cadastro",
    items: [
      {
        id: "quem-cria-conta",
        question: "Quem pode criar conta?",
        answer: ["Cada cargo entra de um jeito:"],
        list: [
          { term: "Responsável", text: "cria a própria conta na tela de acesso" },
          { term: "Aluno", text: "cria a própria conta informando o e-mail de um responsável já cadastrado, ou é cadastrado pelo professor" },
          { term: "Professor", text: "recebe a conta da equipe da escola" },
          { term: "Equipe", text: "recebe o acesso quando a escola passa a usar o Marco" },
        ],
      },
      {
        id: "por-que-responsavel",
        question: "Por que toda conta de aluno precisa de um responsável?",
        answer: [
          "Porque o aluno é menor de idade. O responsável autoriza o uso dos dados antes de qualquer atividade e pode retirar essa autorização quando quiser. Até lá, a conta do aluno existe, mas não registra estudo.",
        ],
      },
      {
        id: "turma",
        question: "Quem coloca o aluno numa turma?",
        answer: [
          "A equipe da escola. Não existe código para entrar em turma: a escola monta a lista e só inclui alunos com autorização do responsável.",
        ],
      },
    ],
  },
  {
    id: "privacidade",
    title: "Autorização e privacidade",
    items: [
      {
        id: "retirar-autorizacao",
        question: "O que acontece se o responsável retirar a autorização?",
        answer: [
          "O Marco para de usar os dados do aluno, desfaz o vínculo com o WhatsApp e tira o aluno das turmas. O responsável pode autorizar de novo depois.",
        ],
      },
      {
        id: "quem-ve",
        question: "Quem vê o desempenho do aluno?",
        answer: [
          "O próprio aluno, o responsável e os professores das turmas dele. A equipe da escola vê os números da escola para organizar turmas e acompanhar o uso.",
        ],
      },
      {
        id: "conteudo-gerado",
        question: "Questões geradas por IA chegam direto aos alunos?",
        answer: [
          "Não. Toda questão gerada passa por uma verificação automática e só aparece para os alunos depois que um professor aprova.",
        ],
      },
    ],
  },
  {
    id: "escola",
    title: "Escola e professores",
    items: [
      {
        id: "professor-faz",
        question: "O que o professor faz no Marco?",
        answer: [
          "Acompanha as turmas pelo mapa de domínio, passa tarefas, cadastra alunos e revisa explicações, questões e minijogos antes de chegarem aos alunos.",
        ],
      },
      {
        id: "equipe-faz",
        question: "O que a equipe da escola faz no Marco?",
        answer: [
          "Cria as turmas, define o professor de cada uma, aloca os alunos, cadastra professores e acompanha o uso do app na escola.",
        ],
      },
    ],
  },
];
