"""Língua Portuguesa — Ensino Fundamental II (seed sintético).

Mapeamento proposto no design (a validar por educadores): Capítulo = Eixo/Prática de
linguagem, Seção = Objeto de conhecimento (com o campo de atuação quando relevante),
Nó = Habilidade. Habilidades EF67/EF69/EF89 abrangem faixas de anos.
"""

from app.seed.types import ChapterDef, DisciplineSeed, ExtraContentDef, NodeDef, SectionDef, q

D = "lingua_portuguesa"
EIXO = "Eixo / Prática de linguagem"
AV = "a_validar"

chapters = [
    ChapterDef("LP-LEI", D, "Leitura", 1, EIXO),
    ChapterDef("LP-PRO", D, "Produção de textos", 2, EIXO),
    ChapterDef("LP-ORA", D, "Oralidade", 3, EIXO),
    ChapterDef("LP-ALS", D, "Análise linguística/semiótica", 4, EIXO),
]

sections = [
    SectionDef("LP-LEI-JOR", "LP-LEI", "Reconstrução e reflexão sobre textos jornalísticos e argumentativos", 1,
               "Jornalístico-midiático"),
    SectionDef("LP-LEI-LIT", "LP-LEI", "Leitura de textos literários", 2, "Artístico-literário"),
    SectionDef("LP-PRO-TEX", "LP-PRO", "Planejamento, textualização e revisão", 1, "Todos os campos"),
    SectionDef("LP-ORA-EXP", "LP-ORA", "Oralização e leitura expressiva", 1, "Artístico-literário"),
    SectionDef("LP-ALS-ORT", "LP-ALS", "Fono-ortografia e pontuação", 1),
    SectionDef("LP-ALS-MOR", "LP-ALS", "Morfossintaxe", 2),
    SectionDef("LP-ALS-SEM", "LP-ALS", "Semântica, estilo e variação linguística", 3),
]

nodes = [
    NodeDef(
        "EF67LP28", "LP-LEI-LIT", "Ler e compreender narrativas com autonomia", 6,
        "Ler, de forma autônoma, e compreender narrativas (romances infantojuvenis, contos, crônicas etc.), "
        "selecionando estratégias de leitura adequadas.",
        ("narrativa", "personagem", "trecho", "informação"),
        "Ler bem uma narrativa é saber quem são os personagens, onde e quando a história acontece e qual é o "
        "problema que move a trama. Volte ao trecho quando tiver dúvida: a informação costuma estar no texto, "
        "e algumas precisam ser deduzidas pelas pistas.",
        grade_max=7, order=1, mapping_status=AV,
    ),
    NodeDef(
        "EF69LP47", "LP-LEI-LIT", "Elementos da narrativa: tempo, espaço, narrador e discurso", 6,
        "Analisar, em textos narrativos ficcionais, formas de composição, recursos que marcam a passagem do "
        "tempo, a caracterização de cenários e personagens e os tipos de discurso.",
        ("narrador", "discurso direto", "tempo", "cenário"),
        "Toda narrativa tem narrador, personagens, tempo e cenário. O narrador pode participar da história "
        "(1ª pessoa) ou só observar (3ª pessoa). No discurso direto o personagem fala com as próprias "
        "palavras, geralmente com travessão; no indireto, o narrador conta o que ele disse.",
        grade_max=9, order=2, mapping_status=AV,
    ),
    NodeDef(
        "EF69LP03", "LP-LEI-JOR", "Identificar o fato central de uma notícia", 6,
        "Identificar, em notícias, o fato central, suas principais circunstâncias e eventuais decorrências.",
        ("notícia", "fato", "manchete", "lide"),
        "A notícia relata um fato real e recente. A manchete resume o fato, e o primeiro parágrafo, chamado "
        "lide, costuma responder: o quê, quem, quando, onde, como e por quê. Depois vêm os detalhes e as "
        "consequências.",
        grade_max=9, order=1, mapping_status=AV,
    ),
    NodeDef(
        "EF69LP05", "LP-LEI-JOR", "Humor, ironia e crítica em tirinhas, charges e memes", 6,
        "Inferir e justificar, em textos multissemióticos (tirinhas, charges, memes), o efeito de humor, "
        "ironia e/ou crítica.",
        ("ironia", "humor", "charge", "tirinha"),
        "Em tirinhas, charges e memes, o sentido nasce da combinação entre imagem e palavra. A ironia diz o "
        "contrário do que se quer dizer; o humor muitas vezes vem de um duplo sentido; e a charge costuma "
        "fazer uma crítica a um fato atual.",
        grade_max=9, order=2, mapping_status=AV,
    ),
    NodeDef(
        "EF89LP04", "LP-LEI-JOR", "Identificar tese e argumentos em textos de opinião", 8,
        "Identificar e avaliar teses/opiniões, argumentos e contra-argumentos em textos argumentativos.",
        ("tese", "argumento", "opinião", "contra-argumento"),
        "Num texto argumentativo, a tese é a opinião principal que o autor defende. Os argumentos são as "
        "razões que sustentam a tese, como dados e exemplos. Um contra-argumento é uma razão contrária, que "
        "o autor pode citar para depois responder.",
        grade_max=9, order=3, mapping_status=AV,
    ),
    NodeDef(
        "EF69LP07", "LP-PRO-TEX", "Produzir textos adequados ao gênero e ao contexto", 6,
        "Produzir textos em diferentes gêneros, considerando sua adequação ao contexto de produção e "
        "circulação, ao modo, à variedade linguística e ao estilo.",
        ("gênero", "contexto", "leitor", "linguagem formal"),
        "Antes de escrever, pense no gênero (aviso, notícia, carta, resenha), em quem vai ler e onde o texto "
        "vai circular. Esse contexto decide o formato e a linguagem: para a prefeitura, linguagem formal; "
        "para um bilhete ao colega, pode ser mais informal.",
        grade_max=9, order=1, mapping_status=AV,
    ),
    NodeDef(
        "EF69LP08", "LP-PRO-TEX", "Revisar e editar o próprio texto", 6,
        "Revisar/editar o texto produzido tendo em vista sua adequação ao contexto, às características do "
        "gênero e aos aspectos de textualidade.",
        ("revisão", "repetição", "clareza", "concordância"),
        "Revisar é reler o texto como se fosse o leitor. Procure frases ambíguas, repetição de palavras "
        "(troque por pronomes ou sinônimos), problemas de concordância e pontuação, e confira se a "
        "informação está correta. Clareza vem antes de enfeite.",
        grade_max=9, order=2, mapping_status=AV,
    ),
    NodeDef(
        "EF69LP53", "LP-ORA-EXP", "Ler em voz alta com expressividade", 6,
        "Ler em voz alta textos literários diversos, expressando a compreensão por meio de entonação, ritmo, "
        "pausas e variação de voz.",
        ("entonação", "pausa", "ritmo", "voz"),
        "Ler em voz alta é interpretar. A pontuação guia a entonação: a pergunta sobe no final e a exclamação "
        "ganha emoção. As pausas e o ritmo ajudam o público a acompanhar, e mudar a voz dá vida a cada "
        "personagem.",
        grade_max=9, order=1, mapping_status=AV,
    ),
    NodeDef(
        "EF67LP32", "LP-ALS-ORT", "Escrever com correção ortográfica", 6,
        "Escrever palavras com correção ortográfica, obedecendo às convenções da língua escrita.",
        ("ortografia", "palavra", "letra", "dicionário"),
        "A ortografia é a forma oficial de escrever cada palavra. Algumas regras ajudam (como o uso de "
        "-isar em palavras derivadas de base com s, como 'paralisar'), mas muitas palavras precisam ser "
        "memorizadas: na dúvida, consulte o dicionário.",
        grade_max=7, order=1, mapping_status=AV,
    ),
    NodeDef(
        "EF67LP33", "LP-ALS-ORT", "Pontuar textos adequadamente", 6,
        "Pontuar textos adequadamente.",
        ("pontuação", "vírgula", "ponto", "vocativo"),
        "A pontuação organiza o texto e muda o sentido. O ponto final encerra afirmações, o ponto de "
        "interrogação marca perguntas e a vírgula separa itens de uma lista e o vocativo, como em "
        "'Maria, venha cá!'.",
        grade_max=7, order=2, mapping_status=AV,
    ),
    NodeDef(
        "EF06LP04", "LP-ALS-MOR", "Classes de palavras: substantivo, adjetivo e verbo", 6,
        "Analisar a função e as flexões de substantivos, adjetivos e de verbos nos modos indicativo, "
        "subjuntivo e imperativo.",
        ("substantivo", "adjetivo", "verbo", "modo"),
        "Substantivo nomeia seres e coisas; adjetivo dá característica ao substantivo; verbo indica ação, "
        "estado ou fenômeno. O verbo tem modos: indicativo (certeza), subjuntivo (dúvida ou hipótese) e "
        "imperativo (ordem ou pedido).",
        order=1, mapping_status=AV,
    ),
    NodeDef(
        "EF07LP06", "LP-ALS-MOR", "Concordância nominal e verbal", 7,
        "Empregar as regras básicas de concordância nominal e verbal em situações comunicativas e na "
        "produção de textos.",
        ("concordância", "sujeito", "verbo", "plural"),
        "Na concordância verbal, o verbo combina com o sujeito: 'as meninas chegaram'. Na concordância "
        "nominal, artigos e adjetivos combinam com o substantivo em gênero e número. Atenção: o verbo haver "
        "no sentido de existir fica no singular: 'havia muitos alunos'.",
        order=2, mapping_status=AV,
    ),
    NodeDef(
        "EF08LP06", "LP-ALS-MOR", "Termos da oração: sujeito, predicado e complementos", 8,
        "Identificar os termos constitutivos da oração (sujeito e seus modificadores, verbo e seus "
        "complementos e modificadores).",
        ("sujeito", "predicado", "objeto direto", "oração"),
        "Numa oração, o sujeito é o termo sobre o qual se declara algo, e o predicado é o que se declara. "
        "O objeto direto completa o verbo sem preposição, e o adjunto adverbial indica circunstâncias como "
        "lugar e tempo. Verbos de fenômenos da natureza formam oração sem sujeito.",
        order=3, mapping_status=AV,
    ),
    NodeDef(
        "EF09LP08", "LP-ALS-MOR", "Conjunções e relações entre orações", 9,
        "Identificar a relação que conjunções coordenativas e subordinativas estabelecem entre as orações "
        "que conectam.",
        ("conjunção", "oposição", "causa", "conclusão"),
        "As conjunções ligam orações e criam sentido: 'mas' indica oposição, 'porque' indica causa, "
        "'portanto' indica conclusão e 'embora' indica concessão. Trocar a conjunção pode mudar todo o "
        "raciocínio do texto.",
        order=4, mapping_status=AV,
    ),
    NodeDef(
        "EF67LP38", "LP-ALS-SEM", "Figuras de linguagem", 6,
        "Analisar os efeitos de sentido do uso de figuras de linguagem, como comparação, metáfora, "
        "personificação e hipérbole.",
        ("comparação", "metáfora", "personificação", "hipérbole"),
        "Figuras de linguagem criam efeitos de sentido. A comparação usa 'como' ('rápida como um raio'); a "
        "metáfora compara sem o 'como' ('ele é uma enciclopédia'); a personificação dá ações humanas a "
        "coisas; e a hipérbole exagera ('um milhão de vezes').",
        grade_max=7, order=1, mapping_status=AV,
    ),
    NodeDef(
        "EF69LP55", "LP-ALS-SEM", "Variedades linguísticas e preconceito linguístico", 6,
        "Reconhecer as variedades da língua falada, o conceito de norma-padrão e o de preconceito "
        "linguístico.",
        ("variedade linguística", "norma-padrão", "preconceito linguístico", "sotaque"),
        "A língua varia conforme a região, a época, o grupo social e a situação. A norma-padrão é a "
        "variedade esperada em situações formais, mas as outras variedades não são erradas: julgar alguém "
        "pelo jeito de falar ou pelo sotaque é preconceito linguístico.",
        grade_max=9, order=2, mapping_status=AV,
    ),
]

edges = [
    ("EF67LP28", "EF69LP47"),
    ("EF67LP28", "EF69LP03"),
    ("EF69LP03", "EF89LP04"),
    ("EF09LP08", "EF89LP04"),  # entre capítulos
    ("EF67LP38", "EF69LP05"),  # entre capítulos
    ("EF67LP32", "EF67LP33"),
    ("EF06LP04", "EF07LP06"),
    ("EF07LP06", "EF08LP06"),
    ("EF08LP06", "EF09LP08"),
    ("EF07LP06", "EF69LP55"),
    ("EF67LP33", "EF69LP07"),  # entre capítulos
    ("EF06LP04", "EF69LP07"),  # entre capítulos
    ("EF69LP07", "EF69LP08"),
    ("EF07LP06", "EF69LP08"),  # entre capítulos
    ("EF67LP32", "EF69LP08"),  # entre capítulos
    ("EF67LP28", "EF69LP53"),  # entre capítulos
    ("EF67LP33", "EF69LP53"),  # entre capítulos
]

TEXTO_A = (
    "Leia: \"Naquela manhã, Joana acordou cedo, pegou a mochila e correu para o ponto de ônibus. Quando chegou, "
    "percebeu que tinha esquecido o caderno de desenho, justamente no dia da exposição da escola.\" "
)
TEXTO_N = (
    "Leia a notícia: \"Chuva forte alaga ruas do centro de Vila Nova. Na tarde desta terça-feira, uma chuva de "
    "duas horas alagou cinco ruas do centro de Vila Nova. Segundo a Defesa Civil, ninguém ficou ferido, mas o "
    "trânsito ficou interrompido até a noite.\" "
)
TEXTO_O = (
    "Leia: \"As escolas deveriam ter mais aulas ao ar livre. Estudos mostram que o contato com a natureza melhora "
    "a concentração. Além disso, atividades fora da sala estimulam a cooperação entre os alunos.\" "
)
ENEM = "Autoral (estilo ENEM) — seed sintético"
EDITORA = "Parceria editorial (simulada) — seed sintético"

questions = [
    # EF67LP28
    q("EF67LP28-q1", "EF67LP28", 1, TEXTO_A + "Para onde Joana correu?", "Para o ponto de ônibus",
      ["Para o ponto de ônibus", "Para a escola", "Para casa", "Para a exposição"]),
    q("EF67LP28-q2", "EF67LP28", 2, TEXTO_A + "O que Joana esqueceu?", "O caderno de desenho",
      ["O caderno de desenho", "A mochila", "O ônibus", "O lanche"]),
    q("EF67LP28-q3", "EF67LP28", 3, TEXTO_A + "Por que esquecer o caderno era um problema maior naquele dia?",
      "Porque era o dia da exposição da escola",
      ["Porque era o dia da exposição da escola", "Porque ela perdeu o ônibus", "Porque a mochila estava vazia",
       "Porque estava chovendo"]),
    q("EF67LP28-q4", "EF67LP28", 4, TEXTO_A + "No texto, a palavra 'justamente' indica que:",
      "o esquecimento aconteceu no pior momento possível",
      ["o esquecimento aconteceu no pior momento possível", "Joana é uma pessoa justa", "a exposição foi cancelada",
       "o caderno era novo"]),
    # EF69LP47
    q("EF69LP47-q1", "EF69LP47", 2,
      "Em 'Era uma vez, num reino distante, um menino que falava com os pássaros', qual trecho indica o cenário?",
      "num reino distante", ["num reino distante", "Era uma vez", "um menino", "falava com os pássaros"]),
    q("EF69LP47-q2", "EF69LP47", 3,
      "Em 'Ontem fui à praia; amanhã volto à escola', as palavras 'ontem' e 'amanhã' marcam:",
      "a passagem do tempo", ["a passagem do tempo", "o lugar", "o narrador", "o conflito"]),
    q("EF69LP47-q3", "EF69LP47", 4, "Em qual trecho aparece discurso direto?", "— Vou chegar cedo! — disse Ana.",
      ["— Vou chegar cedo! — disse Ana.", "Ana disse que chegaria cedo.", "Ana chegou cedo.", "Ana pensou em chegar cedo."]),
    q("EF69LP47-q4", "EF69LP47", 5,
      "Num conto que começa assim: 'Eu nunca imaginei que aquela carta mudaria minha vida', o narrador é:",
      "personagem (1ª pessoa)",
      ["personagem (1ª pessoa)", "observador (3ª pessoa)", "onisciente (3ª pessoa)", "não há narrador"], source=EDITORA),
    # EF69LP03
    q("EF69LP03-q1", "EF69LP03", 1, TEXTO_N + "Qual é o fato central da notícia?",
      "Uma chuva forte alagou ruas do centro",
      ["Uma chuva forte alagou ruas do centro", "A Defesa Civil foi criada", "O trânsito é sempre ruim",
       "Uma terça-feira ensolarada"]),
    q("EF69LP03-q2", "EF69LP03", 2, TEXTO_N + "Quando aconteceu o fato?", "Na tarde de terça-feira",
      ["Na tarde de terça-feira", "Na manhã de domingo", "De madrugada", "O texto não informa"]),
    q("EF69LP03-q3", "EF69LP03", 3, TEXTO_N + "Qual foi uma consequência do fato?",
      "O trânsito ficou interrompido até a noite",
      ["O trânsito ficou interrompido até a noite", "A chuva durou duas horas", "A Defesa Civil existe",
       "Vila Nova é uma cidade"]),
    q("EF69LP03-q4", "EF69LP03", 4, TEXTO_N + "Qual é a função da informação atribuída à Defesa Civil?",
      "Dar credibilidade à notícia com uma fonte oficial",
      ["Dar credibilidade à notícia com uma fonte oficial", "Expressar a opinião do jornalista", "Fazer propaganda",
       "Contar uma história inventada"], source=ENEM),
    # EF69LP05
    q("EF69LP05-q1", "EF69LP05", 2,
      "Numa tirinha, um personagem olha a chuva forte pela janela e diz: 'Que dia lindo para um piquenique!'. "
      "O efeito dessa fala é de:", "ironia", ["ironia", "elogio sincero", "informação científica", "pedido de ajuda"]),
    q("EF69LP05-q2", "EF69LP05", 3,
      "Uma charge mostra um rio cheio de lixo com uma placa: 'Proibido pescar: peixes em extinção'. A crítica é sobre:",
      "a poluição dos rios", ["a poluição dos rios", "a pesca esportiva", "o preço do peixe", "a falta de placas"]),
    q("EF69LP05-q3", (("EF69LP05", 2), ("EF67LP38", 1)), 4,
      "Na tirinha, o menino pergunta 'Você tem horas?' e o amigo responde 'Tenho, mas estou usando todas'. "
      "O humor vem:", "do duplo sentido da expressão 'ter horas'",
      ["do duplo sentido da expressão 'ter horas'", "de um erro de ortografia", "da descrição do cenário",
       "de uma rima"]),
    q("EF69LP05-q4", "EF69LP05", 5,
      "Um meme mostra um gato com cara séria e a legenda 'Eu na segunda-feira às 7h'. O efeito de sentido depende "
      "principalmente:", "da relação entre a imagem e a legenda",
      ["da relação entre a imagem e a legenda", "só da legenda", "só da imagem", "da cor das letras"], source=ENEM),
    # EF89LP04
    q("EF89LP04-q1", "EF89LP04", 2, TEXTO_O + "Qual é a tese do texto?",
      "As escolas deveriam ter mais aulas ao ar livre",
      ["As escolas deveriam ter mais aulas ao ar livre", "Existem estudos sobre a natureza", "Os alunos cooperam",
       "A natureza é bonita"]),
    q("EF89LP04-q2", "EF89LP04", 3, TEXTO_O + "Qual destas frases é um argumento que sustenta a tese?",
      "O contato com a natureza melhora a concentração",
      ["O contato com a natureza melhora a concentração", "As escolas deveriam ter mais aulas ao ar livre",
       "As salas são grandes", "Os alunos gostam do recreio"]),
    q("EF89LP04-q3", (("EF89LP04", 2), ("EF09LP08", 1)), 4, TEXTO_O + "A expressão 'Além disso' tem a função de:",
      "acrescentar um novo argumento",
      ["acrescentar um novo argumento", "contrariar o argumento anterior", "concluir o texto", "indicar tempo"]),
    q("EF89LP04-q4", "EF89LP04", 5, TEXTO_O + "Qual seria um contra-argumento a essa tese?",
      "Aulas ao ar livre dependem do clima e podem ser canceladas",
      ["Aulas ao ar livre dependem do clima e podem ser canceladas", "A natureza melhora a concentração",
       "A cooperação é importante", "Estudos confirmam a tese"], source=ENEM),
    # EF69LP07
    q("EF69LP07-q1", "EF69LP07", 1, "Para avisar os colegas sobre uma reunião, o gênero mais adequado é:",
      "um aviso ou comunicado", ["um aviso ou comunicado", "um poema", "uma receita", "uma fábula"]),
    q("EF69LP07-q2", "EF69LP07", 2, "Numa carta de reclamação para a prefeitura, a linguagem mais adequada é:",
      "formal e respeitosa",
      ["formal e respeitosa", "cheia de gírias", "em versos rimados", "com abreviações de mensagem de celular"]),
    q("EF69LP07-q3", "EF69LP07", 3, "Qual elemento NÃO costuma aparecer numa notícia?", "Moral da história",
      ["Moral da história", "Manchete", "Lide (o quê, quem, quando, onde)", "Fonte das informações"]),
    q("EF69LP07-q4", "EF69LP07", 4,
      "Você vai escrever a resenha de um filme para o jornal da escola. O que é essencial incluir?",
      "Um resumo e uma avaliação crítica com argumentos",
      ["Um resumo e uma avaliação crítica com argumentos", "Apenas a lista de atores", "Somente uma nota de 0 a 10",
       "Uma receita de pipoca"], source=EDITORA),
    # EF69LP08
    q("EF69LP08-q1", (("EF69LP08", 2), ("EF07LP06", 1)), 2,
      "Ao revisar a frase 'Os menino chegou cedo', o que deve ser corrigido?",
      "A concordância: 'Os meninos chegaram cedo'",
      ["A concordância: 'Os meninos chegaram cedo'", "A pontuação", "A acentuação", "Nada"]),
    q("EF69LP08-q2", "EF69LP08", 3,
      "Num texto, a palavra 'ele' aparece seis vezes seguidas para o mesmo personagem. Uma boa revisão seria:",
      "trocar algumas ocorrências por sinônimos ou pelo nome do personagem",
      ["trocar algumas ocorrências por sinônimos ou pelo nome do personagem", "apagar o personagem",
       "repetir ainda mais", "trocar tudo por 'isso'"]),
    q("EF69LP08-q3", "EF69LP08", 4,
      "Frase original: 'Vi o acidente da janela do ônibus que estava parado.' Qual versão revisada está mais clara?",
      "Da janela do ônibus, que estava parado, vi o acidente.",
      ["Da janela do ônibus, que estava parado, vi o acidente.", "Vi ônibus acidente janela parado.",
       "O acidente viu a janela.", "Janela, ônibus, acidente."]),
    q("EF69LP08-q4", "EF69LP08", 5,
      "Ao revisar uma notícia para o site da escola, além da ortografia, o que deve ser verificado?",
      "Se as informações estão corretas e se o título resume o fato",
      ["Se as informações estão corretas e se o título resume o fato", "Se o texto tem rimas",
       "Se há emojis suficientes", "Se o texto é o mais longo possível"]),
    # EF69LP53
    q("EF69LP53-q1", (("EF69LP53", 2), ("EF67LP33", 1)), 1,
      "Ao ler em voz alta uma frase terminada em ponto de interrogação, a entonação deve:",
      "subir no final, como uma pergunta",
      ["subir no final, como uma pergunta", "ser igual à de uma afirmação", "ficar em silêncio", "ser sussurrada"]),
    q("EF69LP53-q2", "EF69LP53", 2, "Ao ler um poema para a turma, o que ajuda a transmitir o ritmo?",
      "Respeitar as pausas dos versos e estrofes",
      ["Respeitar as pausas dos versos e estrofes", "Ler o mais rápido possível", "Ignorar a pontuação",
       "Ler sem olhar para o público"]),
    q("EF69LP53-q3", "EF69LP53", 3, "Num trecho de suspense, a leitura mais expressiva tende a usar:",
      "voz mais baixa e pausas",
      ["voz mais baixa e pausas", "voz muito alta e rápida o tempo todo", "tom de piada", "nenhuma variação"]),
    q("EF69LP53-q4", "EF69LP53", 4, "Na leitura dramatizada de um diálogo, o leitor deve:",
      "diferenciar a voz de cada personagem",
      ["diferenciar a voz de cada personagem", "ler tudo com a mesma voz", "pular as falas", "ler só o narrador"]),
    # EF67LP32
    q("EF67LP32-q1", "EF67LP32", 1, "Qual palavra está escrita corretamente?", "exceção",
      ["exceção", "esceção", "exseção", "ecseção"]),
    q("EF67LP32-q2", "EF67LP32", 2, "Complete com o verbo trazer no passado: 'Ele ___ a bola.'", "trouxe",
      ["trouxe", "trousse", "troxe", "trouce"]),
    q("EF67LP32-q3", "EF67LP32", 3, "Qual palavra está escrita corretamente?", "paralisar",
      ["paralisar", "paralizar", "parallizar", "paralisár"]),
    q("EF67LP32-q4", "EF67LP32", 4, "Em qual frase 'mas' e 'mais' estão usados corretamente?",
      "Quero mais suco, mas acabou.",
      ["Quero mais suco, mas acabou.", "Quero mas suco, mais acabou.", "Quero mais suco, mais acabou.",
       "Quero mas suco, mas acabou."]),
    # EF67LP33
    q("EF67LP33-q1", "EF67LP33", 1, "Qual sinal deve terminar a frase 'Que horas são'?", "?", ["?", "!", ".", ","]),
    q("EF67LP33-q2", "EF67LP33", 2, "Qual frase está pontuada corretamente?", "Comprei arroz, feijão, ovos e leite.",
      ["Comprei arroz, feijão, ovos e leite.", "Comprei, arroz feijão ovos e leite.",
       "Comprei arroz feijão, ovos, e, leite.", "Comprei arroz feijão ovos e leite,"]),
    q("EF67LP33-q3", "EF67LP33", 3, "Em 'Maria, venha cá!', a vírgula separa:", "o vocativo",
      ["o vocativo", "o sujeito do verbo", "duas orações", "um adjetivo"]),
    q("EF67LP33-q4", "EF67LP33", 4, "Em qual par de frases a vírgula muda o sentido?",
      "'Não, quero sair.' e 'Não quero sair.'",
      ["'Não, quero sair.' e 'Não quero sair.'", "'Eu gosto de bolo.' e 'Eu gosto de bolo!'",
       "'Ela chegou.' e 'Ela chegou...'", "'Oi.' e 'Oi!'"]),
    # EF06LP04
    q("EF06LP04-q1", "EF06LP04", 1, "Na frase 'O cachorro bravo latiu', qual palavra é um substantivo?", "cachorro",
      ["cachorro", "bravo", "latiu", "O"]),
    q("EF06LP04-q2", "EF06LP04", 2, "Na frase 'A menina alegre cantou', qual palavra é o adjetivo?", "alegre",
      ["alegre", "menina", "cantou", "A"]),
    q("EF06LP04-q3", "EF06LP04", 3, "Em 'Faça a lição agora', o verbo está no modo:", "imperativo",
      ["imperativo", "indicativo", "subjuntivo", "infinitivo"]),
    q("EF06LP04-q4", "EF06LP04", 4, "Em 'Se eu estudasse mais, passaria', o verbo 'estudasse' está no modo:",
      "subjuntivo", ["subjuntivo", "indicativo", "imperativo", "gerúndio"]),
    # EF07LP06
    q("EF07LP06-q1", "EF07LP06", 1, "Qual frase está de acordo com a concordância verbal?", "As meninas chegaram.",
      ["As meninas chegaram.", "As meninas chegou.", "A meninas chegaram.", "As menina chegaram."]),
    q("EF07LP06-q2", "EF07LP06", 2, "Qual frase tem a concordância nominal correta?",
      "Comprei camisas e calças novas.",
      ["Comprei camisas e calças novas.", "Comprei camisas e calças nova.", "Comprei camisa e calças novo.",
       "Comprei camisas novo."]),
    q("EF07LP06-q3", "EF07LP06", 3, "Complete: 'Os alunos e a professora ___ ao museu.'", "foram",
      ["foram", "foi", "fomos", "vai"]),
    q("EF07LP06-q4", "EF07LP06", 5, "Qual frase está de acordo com a norma-padrão?", "Havia muitos alunos no pátio.",
      ["Havia muitos alunos no pátio.", "Haviam muitos alunos no pátio.", "Houveram muitos alunos no pátio.",
       "Haverão muitos alunos no pátio."], source=ENEM),
    # EF08LP06
    q("EF08LP06-q1", "EF08LP06", 2, "Em 'O vento derrubou a árvore', qual é o sujeito?", "O vento",
      ["O vento", "derrubou", "a árvore", "árvore"]),
    q("EF08LP06-q2", "EF08LP06", 3, "Em 'Os alunos entregaram o trabalho', o termo 'o trabalho' é:", "objeto direto",
      ["objeto direto", "sujeito", "adjunto adverbial", "predicativo"]),
    q("EF08LP06-q3", "EF08LP06", 4, "Em 'Choveu muito ontem', o sujeito é:", "inexistente (oração sem sujeito)",
      ["inexistente (oração sem sujeito)", "'muito'", "'ontem'", "oculto: 'ele'"]),
    q("EF08LP06-q4", "EF08LP06", 5,
      "Em 'Ontem, na praça, os amigos conversaram animadamente', o termo 'na praça' é:",
      "adjunto adverbial de lugar",
      ["adjunto adverbial de lugar", "sujeito", "objeto direto", "predicativo do sujeito"]),
    # EF09LP08
    q("EF09LP08-q1", "EF09LP08", 2, "Em 'Estudei, mas não passei', a conjunção 'mas' indica:", "oposição",
      ["oposição", "adição", "conclusão", "causa"]),
    q("EF09LP08-q2", "EF09LP08", 3, "Em 'Não fui à aula porque estava doente', a conjunção 'porque' indica:", "causa",
      ["causa", "consequência", "oposição", "tempo"]),
    q("EF09LP08-q3", "EF09LP08", 4,
      "Qual conjunção completa a frase com sentido de conclusão: 'Choveu muito, ___ o jogo foi adiado.'",
      "portanto", ["portanto", "embora", "mas", "se"]),
    q("EF09LP08-q4", "EF09LP08", 5, "Em 'Embora estivesse cansado, terminou a tarefa', a oração com 'embora' expressa:",
      "concessão", ["concessão", "finalidade", "condição", "comparação"]),
    # EF67LP38
    q("EF67LP38-q1", "EF67LP38", 2, "'Ela é rápida como um raio' é um exemplo de:", "comparação",
      ["comparação", "metáfora", "personificação", "hipérbole"]),
    q("EF67LP38-q2", "EF67LP38", 3, "'O vento cantava na janela' é um exemplo de:", "personificação",
      ["personificação", "comparação", "hipérbole", "metonímia"]),
    q("EF67LP38-q3", "EF67LP38", 4, "'Já te disse um milhão de vezes!' é um exemplo de:", "hipérbole",
      ["hipérbole", "comparação", "personificação", "metáfora"]),
    q("EF67LP38-q4", "EF67LP38", 5, "'Aquele aluno é uma enciclopédia' é um exemplo de:", "metáfora",
      ["metáfora", "comparação", "personificação", "hipérbole"]),
    # EF69LP55
    q("EF69LP55-q1", "EF69LP55", 2, "A fala 'Nóis vai no mercado' é:",
      "uma variedade linguística diferente da norma-padrão",
      ["uma variedade linguística diferente da norma-padrão", "um erro que impede a comunicação",
       "uma língua estrangeira", "um texto poético"]),
    q("EF69LP55-q2", "EF69LP55", 3, "Zombar do sotaque de alguém é um exemplo de:", "preconceito linguístico",
      ["preconceito linguístico", "norma-padrão", "variação histórica", "figura de linguagem"]),
    q("EF69LP55-q3", (("EF69LP55", 2), ("EF07LP06", 1)), 4, "Em qual situação a norma-padrão é mais esperada?",
      "Numa entrevista de emprego",
      ["Numa entrevista de emprego", "Numa conversa entre amigos no recreio", "Num bilhete para o irmão",
       "Numa mensagem para a família"]),
    q("EF69LP55-q4", "EF69LP55", 5, "A mudança de 'vossa mercê' para 'vosmecê' e depois 'você' é um caso de:",
      "variação histórica",
      ["variação histórica", "variação regional", "preconceito linguístico", "erro de digitação"], source=EDITORA),
]

extra_content = [
    ExtraContentDef(
        "EF69LP03", "curta",
        "Para achar o fato central de uma notícia, leia a manchete e o lide: eles dizem o quê, quem, quando e onde.",
    ),
    ExtraContentDef(
        "EF69LP03", "aprofundada",
        "Pense na notícia como uma pirâmide de cabeça para baixo: o mais importante vem primeiro. A manchete "
        "resume o fato em poucas palavras. O lide, o primeiro parágrafo, responde às perguntas básicas: o que "
        "aconteceu, com quem, quando, onde, como e por quê. Os parágrafos seguintes trazem detalhes, falas de "
        "fontes (como a Defesa Civil) e as consequências do fato. Se você só tiver tempo de ler o começo, já "
        "saberá o essencial.",
    ),
    ExtraContentDef(
        "EF07LP06", "curta",
        "O verbo concorda com o sujeito, e o adjetivo concorda com o substantivo: 'as meninas chegaram'.",
    ),
    ExtraContentDef(
        "EF67LP38", "curta",
        "Comparação usa 'como'; metáfora compara sem o 'como'; personificação humaniza coisas; hipérbole exagera.",
        trust="gerado_nao_validado", generated_by="llm:mock",
    ),
]

from app.seed.more_questions import LP as _MORE_QUESTIONS  # noqa: E402 (questões extras, todas de múltipla escolha)

questions += _MORE_QUESTIONS

SEED = DisciplineSeed(chapters, sections, nodes, edges, questions, extra_content)
