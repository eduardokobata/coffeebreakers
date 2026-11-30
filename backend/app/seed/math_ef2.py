"""Matemática — Ensino Fundamental II (seed sintético).

Capítulo = Unidade Temática, Seção = Objeto de Conhecimento, Nó = Habilidade.
Códigos BNCC reais; descrições resumidas (o texto oficial está na BNCC).
Vínculos propostos para a PoC e marcados como validados pela equipe — sujeitos a revisão.
"""

from app.seed.types import ChapterDef, DisciplineSeed, ExtraContentDef, NodeDef, SectionDef, q

D = "matematica"
UT = "Unidade Temática"

chapters = [
    ChapterDef("MA-NUM", D, "Números", 1, UT),
    ChapterDef("MA-ALG", D, "Álgebra", 2, UT),
    ChapterDef("MA-GEO", D, "Geometria", 3, UT),
    ChapterDef("MA-GRM", D, "Grandezas e Medidas", 4, UT),
    ChapterDef("MA-PE", D, "Probabilidade e Estatística", 5, UT),
]

sections = [
    SectionDef("MA-NUM-NAT", "MA-NUM", "Sistema de numeração decimal e operações", 1),
    SectionDef("MA-NUM-DIV", "MA-NUM", "Múltiplos e divisores", 2),
    SectionDef("MA-NUM-FRA", "MA-NUM", "Frações", 3),
    SectionDef("MA-NUM-DEC", "MA-NUM", "Decimais e porcentagem", 4),
    SectionDef("MA-NUM-INT", "MA-NUM", "Números inteiros", 5),
    SectionDef("MA-ALG-LIN", "MA-ALG", "Linguagem algébrica e proporcionalidade", 1),
    SectionDef("MA-ALG-EQ", "MA-ALG", "Equações", 2),
    SectionDef("MA-ALG-FUN", "MA-ALG", "Funções", 3),
    SectionDef("MA-GEO-PLA", "MA-GEO", "Plano cartesiano", 1),
    SectionDef("MA-GEO-ANG", "MA-GEO", "Ângulos e triângulos", 2),
    SectionDef("MA-GEO-REL", "MA-GEO", "Relações métricas", 3),
    SectionDef("MA-GRM-MED", "MA-GRM", "Medidas e conversões", 1),
    SectionDef("MA-GRM-ARE", "MA-GRM", "Áreas de figuras planas", 2),
    SectionDef("MA-PE-PRO", "MA-PE", "Probabilidade", 1),
    SectionDef("MA-PE-EST", "MA-PE", "Estatística", 2),
]

nodes = [
    # --- Números ---------------------------------------------------------
    NodeDef(
        "EF06MA01", "MA-NUM-NAT", "Ler, escrever e comparar números naturais e decimais", 6,
        "Comparar, ordenar, ler e escrever números naturais e racionais com representação decimal finita, "
        "inclusive na reta numérica.",
        ("valor posicional", "decimal", "algarismo", "comparar"),
        "No nosso sistema decimal, o valor de cada algarismo depende da posição. Para comparar números "
        "decimais, olhe primeiro a parte inteira e depois os décimos, centésimos e assim por diante: "
        "0,5 é maior que 0,45 porque 5 décimos é mais que 4 décimos.",
        "Compare 2,3 e 2,03. A parte inteira é igual (2). Nos décimos, 2,3 tem 3 e 2,03 tem 0. "
        "Logo, 2,3 é maior.",
        order=1, p_init=0.35,
    ),
    NodeDef(
        "EF06MA03", "MA-NUM-NAT", "Problemas com as quatro operações", 6,
        "Resolver e elaborar problemas que envolvam cálculos com números naturais (adição, subtração, "
        "multiplicação, divisão e potenciação), com estratégias variadas.",
        ("adição", "subtração", "multiplicação", "divisão", "problema"),
        "Para resolver um problema, descubra o que se pede e qual operação combina com a situação: "
        "juntar é adição, tirar ou comparar é subtração, grupos iguais é multiplicação e repartir é "
        "divisão. Depois confira se a resposta faz sentido.",
        "Uma caixa tem 24 lápis. Em 5 caixas: 24 × 5 = 120 lápis. Grupos iguais, então multiplicação.",
        order=2, p_init=0.35,
    ),
    NodeDef(
        "EF06MA05", "MA-NUM-DIV", "Primos, compostos e critérios de divisibilidade", 6,
        "Classificar números naturais em primos e compostos, estabelecer relações entre números "
        "(múltiplo de, divisor de) e usar critérios de divisibilidade.",
        ("divisor", "múltiplo", "primo", "divisibilidade"),
        "Um número primo tem exatamente dois divisores: 1 e ele mesmo. Os critérios de divisibilidade "
        "ajudam a decidir rápido: um número é divisível por 3 quando a soma dos algarismos é múltiplo "
        "de 3. O MMC é o menor múltiplo comum e o MDC é o maior divisor comum.",
        "MMC de 12 e 20: múltiplos de 12 são 12, 24, 36, 48, 60; múltiplos de 20 são 20, 40, 60. "
        "O menor múltiplo comum é 60.",
        order=1,
    ),
    NodeDef(
        "EF06MA07", "MA-NUM-FRA", "Comparar e ordenar frações", 6,
        "Compreender, comparar e ordenar frações associadas às ideias de partes de inteiros e "
        "resultado de divisão, identificando frações equivalentes.",
        ("fração", "numerador", "denominador", "equivalente"),
        "Numa fração, o denominador diz em quantas partes iguais o inteiro foi dividido e o numerador "
        "diz quantas partes tomamos. Para comparar frações com denominadores diferentes, transforme-as "
        "em frações equivalentes com o mesmo denominador: 2/3 = 4/6.",
        "Quem é maior, 3/8 ou 1/3? Com denominador 24: 3/8 = 9/24 e 1/3 = 8/24. Como 9 > 8, 3/8 é maior.",
        order=1,
    ),
    NodeDef(
        "EF06MA08", "MA-NUM-FRA", "Frações e decimais na reta numérica", 6,
        "Reconhecer que os números racionais positivos podem ser expressos nas formas fracionária e "
        "decimal, relacionando-as a pontos na reta numérica.",
        ("fração", "decimal", "reta numérica", "racional"),
        "Toda fração pode virar número decimal dividindo o numerador pelo denominador: 3/4 = 0,75. "
        "Na reta numérica, frações e decimais iguais ocupam o mesmo ponto, então 1/2 e 0,5 são o "
        "mesmo número racional.",
        "Onde fica 3/4 na reta? Divida o espaço entre 0 e 1 em 4 partes iguais e conte 3 partes: é o "
        "ponto 0,75.",
        order=2,
    ),
    NodeDef(
        "EF06MA10", "MA-NUM-FRA", "Somar e subtrair frações", 6,
        "Resolver e elaborar problemas que envolvam adição ou subtração com números racionais "
        "positivos na representação fracionária.",
        ("fração", "denominador", "numerador", "equivalente"),
        "Com o mesmo denominador, somamos ou subtraímos só os numeradores: 1/5 + 2/5 = 3/5. Com "
        "denominadores diferentes, primeiro encontramos frações equivalentes com um denominador comum "
        "(o MMC ajuda) e só então operamos.",
        "1/2 + 1/3: o denominador comum é 6. Então 1/2 = 3/6 e 1/3 = 2/6, e 3/6 + 2/6 = 5/6.",
        order=3,
    ),
    NodeDef(
        "EF06MA11", "MA-NUM-DEC", "Operações com números decimais", 6,
        "Resolver e elaborar problemas com números racionais positivos na representação decimal, "
        "envolvendo as quatro operações.",
        ("decimal", "vírgula", "casas decimais"),
        "Para somar ou subtrair decimais, alinhe as vírgulas e complete com zeros as casas decimais "
        "que faltam. Para multiplicar, multiplique como se não houvesse vírgula e depois conte as "
        "casas decimais dos fatores.",
        "R$ 50,00 menos R$ 18,75: alinhando as vírgulas, 50,00 − 18,75 = 31,25.",
        order=1,
    ),
    NodeDef(
        "EF06MA13", "MA-NUM-DEC", "Porcentagem", 6,
        "Resolver e elaborar problemas que envolvam porcentagens, com base na ideia de "
        "proporcionalidade, sem fazer uso da regra de três.",
        ("porcentagem", "por cento", "desconto"),
        "Porcentagem é uma fração de denominador 100: 15% quer dizer 15 em cada 100. Para achar 10% "
        "de um valor, divida por 10; para 50%, divida por 2. Um desconto de 15% significa pagar 85% "
        "do preço.",
        "15% de desconto em R$ 200: 10% é 20 e 5% é 10, então o desconto é 30 e o preço fica 170.",
        order=2,
    ),
    NodeDef(
        "EF07MA03", "MA-NUM-INT", "Números inteiros na reta numérica", 7,
        "Comparar e ordenar números inteiros em diferentes contextos, incluindo o histórico, "
        "associá-los a pontos da reta numérica e utilizá-los em situações cotidianas.",
        ("inteiro", "negativo", "reta numérica", "oposto"),
        "Números inteiros incluem os negativos. Na reta numérica, quanto mais à direita, maior o "
        "número: por isso −3 é maior que −7. O oposto (ou simétrico) de um número está à mesma "
        "distância do zero, do outro lado.",
        "A temperatura era (−2) °C e subiu 5 °C. Andando 5 casas para a direita a partir de −2 "
        "chegamos a 3 °C.",
        order=1,
    ),
    NodeDef(
        "EF07MA04", "MA-NUM-INT", "Operações com números inteiros", 7,
        "Resolver e elaborar problemas que envolvam operações com números inteiros.",
        ("inteiro", "negativo", "sinal", "oposto"),
        "Na multiplicação e na divisão de inteiros, sinais iguais dão resultado positivo e sinais "
        "diferentes dão resultado negativo. Na adição, pense em ganhos e dívidas: (−4) + 9 é ter uma "
        "dívida de 4 e ganhar 9, sobrando 5.",
        "(−3) × (−6): sinais iguais, resultado positivo. 3 × 6 = 18, então o resultado é 18.",
        order=2,
    ),
    # --- Álgebra ---------------------------------------------------------
    NodeDef(
        "EF07MA13", "MA-ALG-LIN", "Variável e incógnita", 7,
        "Compreender a ideia de variável, representada por letra ou símbolo, para expressar relação "
        "entre duas grandezas, diferenciando-a da ideia de incógnita.",
        ("variável", "incógnita", "expressão algébrica", "letra"),
        "Na álgebra, uma letra pode representar um número. Quando a letra pode assumir vários valores, "
        "chamamos de variável; quando representa um valor desconhecido que queremos descobrir numa "
        "equação, chamamos de incógnita. A expressão algébrica 2n + 5 lê-se 'o dobro de n mais 5'.",
        "Se a = 3, quanto vale 4a − 2? Trocamos a letra pelo número: 4 × 3 = 12 e 12 − 2 = 10.",
        order=1,
    ),
    NodeDef(
        "EF07MA17", "MA-ALG-LIN", "Grandezas proporcionais", 7,
        "Resolver e elaborar problemas que envolvam variação de proporcionalidade direta e inversa "
        "entre duas grandezas.",
        ("proporcional", "diretamente", "inversamente", "grandeza"),
        "Duas grandezas são diretamente proporcionais quando uma dobra e a outra também dobra, como "
        "quantidade e preço. São inversamente proporcionais quando uma dobra e a outra cai pela metade, "
        "como número de pintores e tempo de trabalho.",
        "3 cadernos custam R$ 15, então 1 caderno custa 15 ÷ 3 = 5 e 5 cadernos custam 5 × 5 = 25.",
        order=2,
    ),
    NodeDef(
        "EF07MA18", "MA-ALG-EQ", "Equações do 1º grau", 7,
        "Resolver e elaborar problemas que possam ser representados por equações polinomiais de 1º "
        "grau, redutíveis à forma ax + b = c.",
        ("equação", "incógnita", "igualdade", "membro"),
        "Uma equação é uma igualdade com uma incógnita. Para resolvê-la, fazemos a mesma operação nos "
        "dois membros até isolar a incógnita, como uma balança que precisa continuar equilibrada.",
        "2x + 3 = 11. Tiramos 3 dos dois membros: 2x = 8. Dividimos os dois membros por 2: x = 4. "
        "Conferindo: 2 × 4 = 8 e 8 + 3 = 11.",
        order=1,
    ),
    NodeDef(
        "EF08MA08", "MA-ALG-EQ", "Sistemas de equações do 1º grau", 8,
        "Resolver e elaborar problemas relacionados ao seu contexto próximo que possam ser "
        "representados por sistemas de equações de 1º grau com duas incógnitas.",
        ("sistema", "equação", "incógnita", "substituição"),
        "Um sistema tem duas equações e duas incógnitas que precisam valer ao mesmo tempo. Pelo método "
        "da substituição, isolamos uma incógnita numa equação e substituímos na outra; pelo método da "
        "adição, somamos as equações para eliminar uma incógnita.",
        "x + y = 10 e x − y = 2. Somando as equações: 2x = 12, então x = 6 e y = 4.",
        order=2,
    ),
    NodeDef(
        "EF09MA09", "MA-ALG-EQ", "Equações do 2º grau", 9,
        "Compreender os processos de fatoração de expressões algébricas e utilizá-los para resolver e "
        "elaborar problemas que possam ser representados por equações polinomiais do 2º grau.",
        ("equação", "fatoração", "raiz", "segundo grau"),
        "Uma equação do 2º grau tem a incógnita elevada ao quadrado e pode ter duas raízes. Pela "
        "fatoração, escrevemos a expressão como um produto igual a zero; se um produto é zero, pelo "
        "menos um dos fatores é zero.",
        "x² − 5x = 0 vira x(x − 5) = 0. Então x = 0 ou x − 5 = 0, isto é, as raízes são 0 e 5.",
        order=3,
    ),
    NodeDef(
        "EF09MA06", "MA-ALG-FUN", "Noção de função", 9,
        "Compreender as funções como relações de dependência unívoca entre duas variáveis e suas "
        "representações numérica, algébrica e gráfica.",
        ("função", "variável", "dependência", "lei de formação"),
        "Uma função relaciona duas variáveis de modo que cada valor de x tem um único valor de y. A lei "
        "de formação mostra essa dependência: no táxi, p = 5 + 3k diz que o preço depende dos "
        "quilômetros rodados.",
        "Em f(x) = 2x + 1, para x = 3: 2 × 3 = 6 e 6 + 1 = 7, então f(3) = 7.",
        order=1,
    ),
    # --- Geometria -------------------------------------------------------
    NodeDef(
        "EF06MA16", "MA-GEO-PLA", "Pontos no plano cartesiano", 6,
        "Associar pares ordenados de números a pontos do plano cartesiano do 1º quadrante, em "
        "situações como a localização dos vértices de um polígono.",
        ("plano cartesiano", "par ordenado", "coordenada", "eixo"),
        "No plano cartesiano, cada ponto é dado por um par ordenado (x, y): primeiro andamos no eixo "
        "horizontal (abscissa) e depois no eixo vertical (ordenada). A ordem importa: (4, 2) é "
        "diferente de (2, 4).",
        "Partindo da origem, 4 para a direita e 2 para cima: chegamos ao ponto (4, 2).",
        order=1,
    ),
    NodeDef(
        "EF06MA27", "MA-GEO-ANG", "Medir e classificar ângulos", 6,
        "Determinar medidas da abertura de ângulos, por meio de transferidor e/ou tecnologias "
        "digitais, e classificá-los.",
        ("ângulo", "grau", "transferidor", "reto"),
        "Ângulo é a abertura entre duas semirretas e é medido em graus com o transferidor. Um ângulo "
        "reto mede 90°, um agudo mede menos de 90°, um obtuso mede entre 90° e 180° e o raso mede 180°.",
        "Em 20 minutos o ponteiro dos minutos percorre 20/60 da volta: 360 ÷ 3 = 120 graus.",
        order=1,
    ),
    NodeDef(
        "EF07MA24", "MA-GEO-ANG", "Triângulos: existência e soma dos ângulos", 7,
        "Construir triângulos, reconhecer a condição de existência quanto à medida dos lados e "
        "verificar que a soma das medidas dos ângulos internos é 180°.",
        ("triângulo", "ângulo", "lado", "soma dos ângulos"),
        "Em todo triângulo a soma dos ângulos internos é 180°. E só existe triângulo se cada lado for "
        "menor que a soma dos outros dois: com lados 3, 4 e 9 não dá, porque 3 + 4 = 7 e 7 é menor "
        "que 9.",
        "Dois ângulos medem 50° e 60°. Como 50 + 60 = 110, o terceiro mede 180 − 110 = 70 graus.",
        order=2,
    ),
    NodeDef(
        "EF09MA14", "MA-GEO-REL", "Teorema de Pitágoras", 9,
        "Resolver e elaborar problemas de aplicação do teorema de Pitágoras.",
        ("Pitágoras", "hipotenusa", "cateto", "triângulo retângulo"),
        "Num triângulo retângulo, o quadrado da hipotenusa (o lado oposto ao ângulo reto) é igual à "
        "soma dos quadrados dos catetos: a² = b² + c².",
        "Catetos 3 e 4: 3² + 4² = 9 + 16 = 25. A hipotenusa é a raiz de 25, que é 5.",
        order=1,
    ),
    # --- Grandezas e Medidas --------------------------------------------
    NodeDef(
        "EF06MA24", "MA-GRM-MED", "Problemas com medidas e conversões", 6,
        "Resolver e elaborar problemas que envolvam as grandezas comprimento, massa, tempo, "
        "temperatura, área, capacidade e volume, com conversões entre unidades.",
        ("unidade de medida", "metro", "litro", "conversão"),
        "Para converter unidades de medida, lembre as relações: 1 metro tem 100 centímetros, 1 "
        "quilômetro tem 1000 metros, 1 litro tem 1000 mililitros e 1 hora tem 60 minutos. Antes de "
        "somar medidas, deixe todas na mesma unidade.",
        "2,4 km mais 850 m: 2,4 km são 2400 m, e 2400 + 850 = 3250 metros.",
        order=1,
    ),
    NodeDef(
        "EF07MA32", "MA-GRM-ARE", "Área de figuras planas", 7,
        "Resolver e elaborar problemas de cálculo de medida de área de figuras planas que podem ser "
        "decompostas por quadrados, retângulos e/ou triângulos.",
        ("área", "retângulo", "triângulo", "metro quadrado"),
        "A área do retângulo é base vezes altura e a do triângulo é base vezes altura dividido por 2. "
        "Figuras mais complicadas podem ser decompostas em retângulos e triângulos, e somamos as "
        "áreas das partes.",
        "Sala em L: um retângulo 4 × 3 e outro 2 × 2. Áreas: 4 × 3 = 12 e 2 × 2 = 4. Total: 12 + 4 = 16 m².",
        order=1,
    ),
    # --- Probabilidade e Estatística ------------------------------------
    NodeDef(
        "EF06MA30", "MA-PE-PRO", "Probabilidade de eventos simples", 6,
        "Calcular a probabilidade de um evento aleatório, expressando-a por número racional (forma "
        "fracionária, decimal e percentual).",
        ("probabilidade", "evento", "casos possíveis", "casos favoráveis"),
        "A probabilidade de um evento é a razão entre os casos favoráveis e os casos possíveis, quando "
        "todos têm a mesma chance. Num dado comum há 6 casos possíveis, então a probabilidade de sair "
        "o 5 é 1/6.",
        "Urna com 3 bolas azuis e 5 vermelhas: casos possíveis 3 + 5 = 8, favoráveis 3. Probabilidade 3/8.",
        order=1,
    ),
    NodeDef(
        "EF08MA22", "MA-PE-PRO", "Probabilidade e princípio multiplicativo", 8,
        "Calcular a probabilidade de eventos, com base na construção do espaço amostral, utilizando o "
        "princípio multiplicativo.",
        ("probabilidade", "princípio multiplicativo", "espaço amostral", "combinações"),
        "Pelo princípio multiplicativo, se uma escolha tem 3 opções e outra tem 2, há 3 × 2 = 6 "
        "combinações. Esse total forma o espaço amostral, que usamos no denominador da probabilidade.",
        "Duas moedas: espaço amostral 2 × 2 = 4 resultados. Só um é cara-cara, então a probabilidade é 1/4.",
        order=2,
    ),
    NodeDef(
        "EF07MA35", "MA-PE-EST", "Média aritmética", 7,
        "Compreender, em contextos significativos, o significado de média estatística como indicador "
        "da tendência de uma pesquisa e calcular seu valor.",
        ("média", "soma", "valores", "quantidade"),
        "A média aritmética é a soma dos valores dividida pela quantidade de valores. Ela resume um "
        "conjunto de dados num único número, como a nota média de um bimestre.",
        "Notas 7, 8 e 6: a soma é 7 + 8 = 15 e 15 + 6 = 21. Dividindo por 3, a média é 7.",
        order=1,
    ),
]

edges = [
    # Números
    ("EF06MA01", "EF06MA03"),
    ("EF06MA01", "EF06MA07"),
    ("EF06MA01", "EF06MA08"),
    ("EF06MA01", "EF06MA11"),
    ("EF06MA01", "EF07MA03"),
    ("EF06MA03", "EF06MA05"),
    ("EF06MA03", "EF06MA11"),
    ("EF06MA03", "EF07MA04"),
    ("EF06MA05", "EF06MA07"),
    ("EF06MA05", "EF06MA10"),
    ("EF06MA07", "EF06MA08"),
    ("EF06MA07", "EF06MA10"),
    ("EF06MA08", "EF06MA13"),
    ("EF06MA11", "EF06MA13"),
    ("EF07MA03", "EF07MA04"),
    # Álgebra (vários vínculos entre capítulos)
    ("EF06MA01", "EF07MA13"),
    ("EF06MA03", "EF07MA13"),
    ("EF06MA07", "EF07MA17"),
    ("EF06MA13", "EF07MA17"),
    ("EF07MA13", "EF07MA18"),
    ("EF06MA10", "EF07MA18"),
    ("EF07MA04", "EF07MA18"),
    ("EF07MA18", "EF08MA08"),
    ("EF07MA18", "EF09MA09"),
    ("EF07MA13", "EF09MA06"),
    ("EF06MA16", "EF09MA06"),
    # Geometria
    ("EF06MA01", "EF06MA16"),
    ("EF06MA27", "EF07MA24"),
    ("EF07MA24", "EF09MA14"),
    ("EF07MA18", "EF09MA14"),
    # Grandezas e Medidas
    ("EF06MA11", "EF06MA24"),
    ("EF06MA24", "EF07MA32"),
    ("EF06MA03", "EF07MA32"),
    # Probabilidade e Estatística
    ("EF06MA07", "EF06MA30"),
    ("EF06MA30", "EF08MA22"),
    ("EF06MA03", "EF08MA22"),
    ("EF06MA11", "EF07MA35"),
]

MC = "multipla_escolha"

questions = [
    # EF06MA01
    q("EF06MA01-q1", "EF06MA01", 1, "Qual número é maior: 0,5 ou 0,45?", "0,5", ["0,5", "0,45", "São iguais"],
      "5 décimos é mais que 4 décimos, então 0,5 > 0,45."),
    q("EF06MA01-q2", "EF06MA01", 2, "Como se escreve por extenso o número 3405?",
      "Três mil quatrocentos e cinco",
      ["Três mil quatrocentos e cinco", "Três mil e quarenta e cinco", "Trezentos e quarenta e cinco",
       "Três mil quatrocentos e cinquenta"]),
    q("EF06MA01-q3", "EF06MA01", 3, "Em ordem crescente, qual destes números vem primeiro: 2,3; 2,03; 2,33?",
      "2,03", ["2,3", "2,03", "2,33"], "Nos décimos: 2,03 tem 0, os outros têm 3."),
    q("EF06MA01-q4", "EF06MA01", 4, "Numa corrida, os tempos foram 12,08 s, 12,8 s e 12,48 s. Qual foi o menor tempo?",
      "12,08 s", ["12,8 s", "12,48 s", "12,08 s"], source="Autoral (estilo OBMEP) — seed sintético"),
    q("EF06MA01-q5", "EF06MA01", 5,
      "Quantos números com uma casa decimal existem entre 3,2 e 3,9, sem contar esses dois?", "6",
      solution="3,3; 3,4; 3,5; 3,6; 3,7; 3,8 — são 6."),
    # EF06MA03
    q("EF06MA03-q1", "EF06MA03", 1, "Uma caixa tem 24 lápis. Quantos lápis há em 5 caixas?", "120"),
    q("EF06MA03-q2", "EF06MA03", 2, "Ana tinha 350 figurinhas e deu 128 para o irmão. Com quantas ficou?", "222"),
    q("EF06MA03-q3", "EF06MA03", 3,
      "Uma escola vai levar 186 alunos em vans de 15 lugares. Quantas vans são necessárias, no mínimo?", "13",
      solution="186 ÷ 15 dá 12 e sobram 6 alunos, que precisam de mais uma van."),
    q("EF06MA03-q4", "EF06MA03", 4,
      "Um livro custa R$ 38 e um caderno custa R$ 12. Pedro comprou 3 livros e 4 cadernos e pagou com R$ 200. "
      "Quanto recebeu de troco, em reais?", "38", solution="3 × 38 = 114; 4 × 12 = 48; 114 + 48 = 162; 200 − 162 = 38."),
    # EF06MA05
    q("EF06MA05-q1", "EF06MA05", 1, "Qual destes números é primo?", "13", ["9", "15", "13", "21"]),
    q("EF06MA05-q2", "EF06MA05", 2, "Qual destes números é divisível por 3?", "231", ["124", "231", "502", "700"],
      "2 + 3 + 1 = 6, que é múltiplo de 3."),
    q("EF06MA05-q3", "EF06MA05", 3, "Qual é o maior divisor comum (MDC) de 12 e 18?", "6"),
    q("EF06MA05-q4", "EF06MA05", 4,
      "Dois ônibus saem juntos do terminal. Um sai a cada 12 minutos e o outro a cada 20 minutos. "
      "Depois de quantos minutos eles saem juntos de novo?", "60", source="Autoral (estilo OBMEP) — seed sintético"),
    # EF06MA07
    q("EF06MA07-q1", "EF06MA07", 1, "Qual fração é maior?", "1/2", ["1/2", "1/4", "1/8"]),
    q("EF06MA07-q2", "EF06MA07", 2, "Qual fração é equivalente a 2/3?", "4/6", ["4/6", "3/4", "2/6", "4/3"]),
    q("EF06MA07-q3", "EF06MA07", 3, "Entre 3/4, 2/3 e 5/6, qual é a menor fração?", "2/3", ["3/4", "2/3", "5/6"],
      "Com denominador 12: 9/12, 8/12 e 10/12."),
    q("EF06MA07-q4", "EF06MA07", 4,
      "Lia comeu 3/8 de uma pizza e Rui comeu 1/3 da mesma pizza. Quem comeu mais?", "Lia",
      ["Lia", "Rui", "Comeram a mesma quantidade"], "3/8 = 9/24 e 1/3 = 8/24."),
    # EF06MA08
    q("EF06MA08-q1", "EF06MA08", 1, "Qual número decimal corresponde a 1/2?", "0,5", ["0,2", "0,5", "1,2", "0,12"]),
    q("EF06MA08-q2", "EF06MA08", 2, "Qual fração irredutível corresponde a 0,75?", "3/4", ["3/4", "75/10", "7/5", "1/75"]),
    q("EF06MA08-q3", "EF06MA08", 3, "Na reta numérica, qual número fica exatamente no meio entre 0 e 1/2?", "1/4",
      ["1/4", "1/3", "0,3", "1/8"]),
    q(
        "EF06MA08-q4", (("EF06MA08", 2), ("EF06MA07", 1)), 5, "Qual destes números está entre 0,6 e 2/3?", "0,65",
        ["0,65", "0,7", "0,59", "3/4"], "2/3 ≈ 0,667, e 0,65 fica entre 0,6 e 0,667.",
    ),
    # EF06MA10
    q("EF06MA10-q1", "EF06MA10", 1, "Quanto é 1/5 + 2/5?", "3/5", ["3/5", "3/10", "2/5", "1/5"]),
    q("EF06MA10-q2", "EF06MA10", 2, "Quanto é 3/4 − 1/4?", "1/2", ["1/2", "2/8", "1/4", "4/4"]),
    q("EF06MA10-q3", "EF06MA10", 3, "Quanto é 1/2 + 1/3?", "5/6", ["5/6", "2/5", "2/6", "1/6"]),
    q("EF06MA10-q4", "EF06MA10", 4,
      "Uma receita usa 2/3 de xícara de leite e 1/4 de xícara de água. Quanto líquido vai no total?", "11/12",
      ["11/12", "3/7", "3/12", "2/12"], "2/3 = 8/12 e 1/4 = 3/12."),
    q(
        "EF06MA10-q5", (("EF06MA10", 2), ("EF06MA07", 1)), 5,
        "Marta andou 3/4 de km de manhã e 5/6 de km à tarde. Quanto andou a mais à tarde?", "1/12",
        ["1/12", "2/2", "1/2", "8/10"], "5/6 = 10/12 e 3/4 = 9/12.",
        source="Autoral (estilo OBMEP) — seed sintético",
    ),
    # EF06MA11
    q("EF06MA11-q1", "EF06MA11", 1, "Quanto é 2,5 + 1,3?", "3,8"),
    q("EF06MA11-q2", "EF06MA11", 2, "Um caderno custa R$ 7,50. Quanto custam 4 cadernos, em reais?", "30"),
    q("EF06MA11-q3", "EF06MA11", 3, "João tinha R$ 50,00 e gastou R$ 18,75. Quanto sobrou, em reais?", "31,25"),
    q("EF06MA11-q4", "EF06MA11", 4, "Uma garrafa tem 1,5 litro. Quantos copos de 0,25 litro dá para encher?", "6"),
    # EF06MA13
    q("EF06MA13-q1", "EF06MA13", 2, "Quanto é 50% de 80?", "40"),
    q("EF06MA13-q2", "EF06MA13", 3, "Quanto é 10% de 250?", "25"),
    q("EF06MA13-q3", "EF06MA13", 4, "Um tênis de R$ 200 está com 15% de desconto. Qual o novo preço, em reais?", "170",
      source="Autoral (estilo ENEM) — seed sintético"),
    q(
        "EF06MA13-q4", (("EF06MA13", 2), ("EF06MA08", 1)), 5,
        "Numa turma de 25 alunos, 8 usam óculos. Qual a porcentagem de alunos que usam óculos?", "32",
        solution="8/25 = 32/100 = 32%.",
    ),
    # EF07MA03
    q("EF07MA03-q1", "EF07MA03", 1, "Qual número é maior: −3 ou −7?", "−3", ["−3", "−7"]),
    q("EF07MA03-q2", "EF07MA03", 2, "A temperatura era −2 °C e subiu 5 °C. Qual a nova temperatura, em °C?", "3"),
    q("EF07MA03-q3", "EF07MA03", 3, "Qual é o oposto (simétrico) de −12?", "12"),
    q("EF07MA03-q4", "EF07MA03", 4, "Ordenando 4, −1, 0 e −5 do menor para o maior, qual fica em segundo lugar?", "−1",
      ["−5", "−1", "0", "4"]),
    # EF07MA04
    q("EF07MA04-q1", "EF07MA04", 1, "Quanto é (−4) + 9?", "5"),
    q("EF07MA04-q2", "EF07MA04", 2, "Quanto é (−3) × (−6)?", "18"),
    q(
        "EF07MA04-q3", (("EF07MA04", 2), ("EF07MA03", 1)), 3,
        "Um mergulhador está a −15 m e sobe 6 m. Em que posição ele fica, em metros?", "-9",
    ),
    q("EF07MA04-q4", "EF07MA04", 5, "Quanto é (−24) ÷ 4 + (−2) × 3?", "-12"),
    # EF07MA13
    q("EF07MA13-q1", "EF07MA13", 1, "Se x = 4, quanto vale x + 3?", "7"),
    q("EF07MA13-q2", "EF07MA13", 2, "Qual expressão representa 'o dobro de um número n mais 5'?", "2n + 5",
      ["2n + 5", "n + 2 + 5", "2(n + 5)", "n² + 5"]),
    q("EF07MA13-q3", "EF07MA13", 3, "Se a = 3, quanto vale 4a − 2?", "10"),
    q("EF07MA13-q4", "EF07MA13", 4, "Numa sequência, o termo da posição n é 3n + 1. Qual é o termo da posição 10?", "31",
      source="Autoral (estilo OBMEP) — seed sintético"),
    # EF07MA17
    q("EF07MA17-q1", "EF07MA17", 2, "Se 3 cadernos custam R$ 15, quanto custam 5 cadernos, em reais?", "25"),
    q("EF07MA17-q2", "EF07MA17", 3, "Uma receita usa 2 ovos para 6 pessoas. Quantos ovos são necessários para 15 pessoas?", "5"),
    q("EF07MA17-q3", "EF07MA17", 4,
      "4 pintores pintam um muro em 6 horas. Em quantas horas 8 pintores, no mesmo ritmo, pintariam o mesmo muro?", "3"),
    q(
        "EF07MA17-q4", (("EF07MA17", 2), ("EF06MA11", 1)), 5,
        "Num mapa, 2 cm representam 5 km. Quantos km representam 7 cm?", "17,5",
        source="Autoral (estilo ENEM) — seed sintético",
    ),
    # EF07MA18
    q("EF07MA18-q1", "EF07MA18", 1, "Resolva: x + 5 = 12. Quanto vale x?", "7"),
    q("EF07MA18-q2", "EF07MA18", 2, "Resolva: 3x = 24. Quanto vale x?", "8"),
    q("EF07MA18-q3", "EF07MA18", 3, "Resolva: 2x + 3 = 11. Quanto vale x?", "4"),
    q(
        "EF07MA18-q4", (("EF07MA18", 2), ("EF06MA10", 1)), 4,
        "Resolva: x/2 + 1/4 = 3/4. Quanto vale x?", "1", solution="x/2 = 3/4 − 1/4 = 1/2, então x = 1.",
    ),
    q(
        "EF07MA18-q5", (("EF07MA18", 2), ("EF07MA13", 1)), 5,
        "O triplo de um número menos 4 é igual a 17. Qual é o número?", "7",
    ),
    # EF08MA08
    q("EF08MA08-q1", "EF08MA08", 2, "Se x + y = 10 e x − y = 2, quanto vale x?", "6"),
    q("EF08MA08-q2", "EF08MA08", 3,
      "Num estacionamento há carros e motos: 20 veículos e 56 rodas no total. Quantos carros há?", "8",
      source="Autoral (estilo OBMEP) — seed sintético"),
    q("EF08MA08-q3", "EF08MA08", 4,
      "Duas canetas e um lápis custam R$ 8; uma caneta e um lápis custam R$ 5. Quanto custa uma caneta, em reais?", "3"),
    q("EF08MA08-q4", "EF08MA08", 5, "Resolva o sistema 2x + y = 7 e x + 3y = 11. Quanto vale y?", "3"),
    # EF09MA09
    q("EF09MA09-q1", "EF09MA09", 2, "Quais são as soluções de x² = 49?", "7 e −7", ["7 e −7", "7", "49", "−7"]),
    q("EF09MA09-q2", "EF09MA09", 3, "Resolvendo por fatoração, quais são as soluções de x² − 5x = 0?", "0 e 5",
      ["0 e 5", "5", "0 e −5", "1 e 5"]),
    q("EF09MA09-q3", "EF09MA09", 4, "Quais são as raízes de x² − 5x + 6 = 0?", "2 e 3", ["2 e 3", "−2 e −3", "1 e 6", "−1 e 6"]),
    q(
        "EF09MA09-q4", (("EF09MA09", 2), ("EF07MA32", 1)), 5,
        "Um terreno retangular tem comprimento 3 m maior que a largura e área de 40 m². Qual é a largura, em metros?", "5",
        source="Autoral (estilo ENEM) — seed sintético",
    ),
    # EF09MA06
    q("EF09MA06-q1", "EF09MA06", 2, "Na função f(x) = 2x + 1, quanto vale f(3)?", "7"),
    q("EF09MA06-q2", "EF09MA06", 3,
      "Um táxi cobra R$ 5 fixos mais R$ 3 por km. Qual lei representa o preço p em função dos quilômetros k?",
      "p = 5 + 3k", ["p = 5 + 3k", "p = 3 + 5k", "p = 8k", "p = 5k + 3k"]),
    q(
        "EF09MA06-q3", (("EF09MA06", 2), ("EF07MA18", 1)), 4,
        "Nesse táxi (p = 5 + 3k), quantos km foram rodados numa corrida de R$ 41?", "12",
    ),
    q("EF09MA06-q4", "EF09MA06", 5, "Qual destas tabelas NÃO representa uma função de x em y?",
      "x: 1, 1, 2 → y: 3, 5, 7",
      ["x: 1, 2, 3 → y: 2, 4, 6", "x: 1, 1, 2 → y: 3, 5, 7", "x: 0, 1, 2 → y: 5, 5, 5", "x: 2, 3, 4 → y: 1, 0, −1"],
      "Em uma função, x = 1 não pode ter dois valores de y."),
    # EF06MA16
    q("EF06MA16-q1", "EF06MA16", 1, "No par ordenado (3, 5), qual é a abscissa (coordenada x)?", "3"),
    q("EF06MA16-q2", "EF06MA16", 2,
      "Partindo da origem, ande 4 unidades para a direita e 2 para cima. Que ponto você alcança?", "(4, 2)",
      ["(4, 2)", "(2, 4)", "(4, 0)", "(6, 0)"]),
    q("EF06MA16-q3", "EF06MA16", 3,
      "A(1, 1), B(5, 1) e C(5, 4) são vértices do retângulo ABCD. Quais são as coordenadas de D?", "(1, 4)",
      ["(1, 4)", "(4, 1)", "(5, 5)", "(4, 4)"]),
    q("EF06MA16-q4", "EF06MA16", 4, "Qual é a distância, em unidades, entre os pontos (2, 3) e (2, 9)?", "6"),
    # EF06MA27
    q("EF06MA27-q1", "EF06MA27", 1, "Um ângulo de 90° é chamado de:", "reto", ["reto", "agudo", "obtuso", "raso"]),
    q("EF06MA27-q2", "EF06MA27", 2, "Um ângulo de 130° é:", "obtuso", ["obtuso", "agudo", "reto", "raso"]),
    q("EF06MA27-q3", "EF06MA27", 3, "Às 3 h em ponto, quantos graus mede o menor ângulo entre os ponteiros do relógio?", "90"),
    q("EF06MA27-q4", "EF06MA27", 4, "Quantos graus o ponteiro dos minutos gira em 20 minutos?", "120"),
    # EF07MA24
    q("EF07MA24-q1", "EF07MA24", 2, "Dois ângulos de um triângulo medem 50° e 60°. Quanto mede o terceiro, em graus?", "70"),
    q("EF07MA24-q2", "EF07MA24", 3, "É possível construir um triângulo com lados de 3 cm, 4 cm e 9 cm?", "Não", ["Sim", "Não"]),
    q("EF07MA24-q3", "EF07MA24", 4,
      "Num triângulo isósceles, o ângulo diferente mede 40°. Quanto mede cada um dos outros dois, em graus?", "70"),
    q(
        "EF07MA24-q4", (("EF07MA24", 2), ("EF07MA18", 1)), 5,
        "Os ângulos de um triângulo medem x, 2x e 3x. Quanto vale x, em graus?", "30",
    ),
    # EF09MA14
    q("EF09MA14-q1", "EF09MA14", 2, "Os catetos de um triângulo retângulo medem 3 cm e 4 cm. Quanto mede a hipotenusa, em cm?", "5"),
    q("EF09MA14-q2", "EF09MA14", 3, "A hipotenusa de um triângulo retângulo mede 13 e um cateto mede 5. Quanto mede o outro cateto?", "12"),
    q("EF09MA14-q3", "EF09MA14", 4,
      "Uma escada de 10 m está apoiada num muro, com o pé a 6 m da base do muro. A que altura, em metros, ela toca o muro?", "8",
      source="Autoral (estilo ENEM) — seed sintético"),
    q(
        "EF09MA14-q4", (("EF09MA14", 2), ("EF07MA24", 1)), 5,
        "Qual é a medida da diagonal de um retângulo de 9 cm por 12 cm, em cm?", "15",
    ),
    # EF06MA24
    q("EF06MA24-q1", "EF06MA24", 1, "Quantos centímetros há em 2 metros?", "200"),
    q("EF06MA24-q2", "EF06MA24", 2, "Quantos minutos há em 2 horas e meia?", "150"),
    q("EF06MA24-q3", "EF06MA24", 3, "Uma garrafa tem 750 mL. Quantos litros há em 4 garrafas?", "3"),
    q(
        "EF06MA24-q4", (("EF06MA24", 2), ("EF06MA11", 1)), 4,
        "Uma pessoa caminhou 2,4 km e depois mais 850 m. Quantos metros andou no total?", "3250",
    ),
    # EF07MA32
    q("EF07MA32-q1", "EF07MA32", 1, "Qual é a área, em cm², de um retângulo de 5 cm por 3 cm?", "15"),
    q("EF07MA32-q2", "EF07MA32", 2, "Qual é a área, em cm², de um triângulo com base 8 cm e altura 5 cm?", "20"),
    q("EF07MA32-q3", "EF07MA32", 3,
      "Uma sala em forma de L é formada por um retângulo de 4 m × 3 m e outro de 2 m × 2 m. Qual é a área total, em m²?", "16"),
    q(
        "EF07MA32-q4", (("EF07MA32", 2), ("EF06MA24", 1)), 4,
        "Um piso de 6 m por 4 m será coberto com placas quadradas de 50 cm de lado. Quantas placas são necessárias?", "96",
        source="Autoral (estilo ENEM) — seed sintético",
    ),
    # EF06MA30
    q("EF06MA30-q1", "EF06MA30", 1, "Ao lançar uma moeda, qual é a probabilidade de sair cara?", "1/2", ["1/2", "1/3", "1/4", "1"]),
    q("EF06MA30-q2", "EF06MA30", 2, "Ao lançar um dado comum, qual é a probabilidade de sair o número 5?", "1/6",
      ["1/6", "1/5", "5/6", "1/2"]),
    q("EF06MA30-q3", "EF06MA30", 3,
      "Uma urna tem 3 bolas azuis e 5 vermelhas. Qual é a probabilidade de sortear uma bola azul?", "3/8",
      ["3/8", "3/5", "5/8", "1/3"]),
    q(
        "EF06MA30-q4", (("EF06MA30", 2), ("EF06MA07", 1)), 4,
        "Ao lançar um dado comum, qual é a probabilidade de sair um número par maior que 2?", "1/3",
        ["1/3", "1/2", "2/3", "1/6"], "Casos favoráveis: 4 e 6. São 2 em 6, ou seja, 1/3.",
    ),
    # EF08MA22
    q("EF08MA22-q1", "EF08MA22", 2, "Com 3 camisetas e 2 bermudas, quantas combinações diferentes de roupa são possíveis?", "6"),
    q("EF08MA22-q2", "EF08MA22", 3, "Lançando duas moedas, qual é a probabilidade de saírem duas caras?", "1/4",
      ["1/4", "1/2", "1/3", "3/4"]),
    q("EF08MA22-q3", "EF08MA22", 4,
      "Quantas senhas de 3 dígitos (de 0 a 9) podem ser formadas, se os dígitos podem se repetir?", "1000"),
    q("EF08MA22-q4", "EF08MA22", 5, "Lançando dois dados, qual é a probabilidade de a soma ser 7?", "1/6",
      ["1/6", "7/36", "1/12", "1/7"], source="Autoral (estilo OBMEP) — seed sintético"),
    # EF07MA35
    q("EF07MA35-q1", "EF07MA35", 1, "Qual é a média de 4, 6 e 8?", "6"),
    q("EF07MA35-q2", "EF07MA35", 2, "Lia tirou 7, 8 e 6 nas provas. Qual é a média das notas?", "7"),
    q("EF07MA35-q3", (("EF07MA35", 2), ("EF06MA11", 1)), 3,
      "As temperaturas de três dias foram 18,5 °C, 21,5 °C e 23 °C. Qual foi a média, em °C?", "21"),
    q("EF07MA35-q4", "EF07MA35", 5, "A média de 4 notas é 7. Três delas são 6, 8 e 5. Qual é a quarta nota?", "9",
      source="Autoral (estilo ENEM) — seed sintético"),
]

extra_content = [
    ExtraContentDef(
        "EF06MA07", "curta",
        "Mesmo denominador? Compare os numeradores. Denominadores diferentes? Use frações equivalentes "
        "com o mesmo denominador.",
    ),
    ExtraContentDef(
        "EF06MA07", "aprofundada",
        "Imagine uma barra de chocolate. O denominador diz em quantas partes iguais ela foi cortada; o "
        "numerador diz quantas partes você pegou. Por isso 1/2 é maior que 1/4: cortar em 4 deixa cada "
        "pedaço menor. Para comparar 3/4 e 2/3, cortamos as duas barras no mesmo número de partes: "
        "3/4 = 9/12 e 2/3 = 8/12. Agora é só comparar os numeradores: 9 é maior que 8, então 3/4 é maior. "
        "Essas frações que representam a mesma quantidade são chamadas de equivalentes.",
    ),
    ExtraContentDef(
        "EF06MA10", "curta",
        "Denominador igual: some os numeradores. Diferente: ache um denominador comum com frações equivalentes.",
    ),
    ExtraContentDef(
        "EF06MA10", "aprofundada",
        "Só podemos somar partes do mesmo tamanho. Em 1/5 + 2/5 as partes são quintos, então 1/5 + 2/5 = 3/5. "
        "Já em 1/2 + 1/3 as partes têm tamanhos diferentes: metades e terços. Cortamos tudo em sextos, que "
        "servem para os dois casos, porque 6 é múltiplo de 2 e de 3. Assim 1/2 = 3/6 e 1/3 = 2/6, e "
        "3/6 + 2/6 = 5/6. Repare que o denominador não se soma: ele só diz o tamanho da parte. Somamos os "
        "numeradores.",
    ),
    ExtraContentDef(
        "EF07MA18", "curta",
        "Faça a mesma operação nos dois membros da equação até a incógnita ficar sozinha.",
    ),
    ExtraContentDef(
        "EF07MA18", "aprofundada",
        "Pense numa balança equilibrada: de um lado está 2x + 3, do outro está 11. Se tirarmos 3 de um prato, "
        "temos que tirar 3 do outro para manter o equilíbrio: 2x = 8. Se dividirmos um prato em 2 partes "
        "iguais, fazemos o mesmo no outro: x = 4. Esse é o segredo de toda equação: o que fizer num membro, "
        "faça no outro. No fim, confira trocando a incógnita pelo valor: 2 × 4 = 8 e 8 + 3 = 11.",
    ),
    ExtraContentDef(
        "EF07MA13", "curta",
        "Letra que pode mudar de valor é variável; letra que esconde um valor a descobrir numa equação é incógnita.",
    ),
    # Exemplos de outros níveis de confiança (para a PoC mostrar os rótulos)
    ExtraContentDef(
        "EF06MA08", "curta",
        "Para trocar fração por decimal, divida o numerador pelo denominador: 1/4 vira 0,25 na reta numérica.",
        trust="gerado_nao_validado", generated_by="llm:mock",
    ),
    ExtraContentDef(
        "EF06MA13", "curta",
        "Porcentagem é uma fração de denominador 100: 10 por cento de um valor é o valor dividido por 10.",
        trust="gerado_validado", generated_by="llm:mock",
    ),
]

from app.seed.more_questions import MATH as _MORE_QUESTIONS  # noqa: E402 (questões extras, todas de múltipla escolha)

questions += _MORE_QUESTIONS

SEED = DisciplineSeed(chapters, sections, nodes, edges, questions, extra_content)
