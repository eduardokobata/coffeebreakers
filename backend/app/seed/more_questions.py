"""Questões extras do seed (todas de múltipla escolha), somadas às de math_ef2 e lp_ef2.

Ampliam o banco em todas as habilidades e garantem alternativas para os nós que só tinham
questões numéricas, o que também serve ao estudo pelo WhatsApp (que só aceita A–D).
Ids com sufixo -q11 em diante para não colidir com as questões originais.
"""

from app.seed.types import q

MATH = [
    # EF06MA01 · naturais e decimais
    q("EF06MA01-q11", "EF06MA01", 1, "Qual número é maior: 0,7 ou 0,65?", "0,7", ["0,7", "0,65", "São iguais"],
      "7 décimos é mais que 6 décimos, então 0,7 > 0,65."),
    q("EF06MA01-q12", "EF06MA01", 2, "Como se escreve com algarismos o número três mil e quarenta?", "3 040",
      ["3 040", "3 400", "30 040", "3 004"]),
    q("EF06MA01-q13", "EF06MA01", 4, "Qual destes números está entre 1,25 e 1,3?", "1,28", ["1,28", "1,32", "1,2", "1,35"]),
    # EF06MA03 · quatro operações
    q("EF06MA03-q11", "EF06MA03", 1,
      "Uma pizza foi dividida em 8 fatias e 3 amigos comeram 2 fatias cada um. Quantas fatias sobraram?", "2",
      ["2", "3", "5", "6"], "3 × 2 = 6 fatias comidas; 8 − 6 = 2."),
    q("EF06MA03-q12", "EF06MA03", 2, "Um ônibus leva 42 passageiros. Quantos passageiros cabem em 6 ônibus?", "252",
      ["252", "242", "48", "262"], "42 × 6 = 252."),
    q("EF06MA03-q13", "EF06MA03", 3,
      "Uma loja vendeu 145 camisetas na segunda e o dobro disso na terça. Quantas vendeu nos dois dias?", "435",
      ["435", "290", "390", "145"], "Na terça foram 2 × 145 = 290; 145 + 290 = 435."),
    # EF06MA05 · primos e divisibilidade
    q("EF06MA05-q11", "EF06MA05", 1, "Qual destes números é par e múltiplo de 5?", "30", ["15", "25", "30", "35"]),
    q("EF06MA05-q12", "EF06MA05", 3, "Qual destes números é composto?", "21", ["17", "19", "21", "23"],
      "21 = 3 × 7, então tem outros divisores além de 1 e dele mesmo."),
    q("EF06MA05-q13", "EF06MA05", 4, "Qual é o menor múltiplo comum (MMC) de 4 e 6?", "12", ["10", "12", "24", "2"],
      "Múltiplos de 4: 4, 8, 12; múltiplos de 6: 6, 12. O primeiro em comum é 12."),
    # EF06MA07 · comparar frações
    q("EF06MA07-q11", "EF06MA07", 1, "Qual fração é maior: 3/4 ou 1/4?", "3/4", ["3/4", "1/4", "São iguais"]),
    q("EF06MA07-q12", "EF06MA07", 3, "Qual destas frações é equivalente a 2/3?", "4/6", ["4/6", "3/2", "2/6", "4/9"],
      "Multiplicando numerador e denominador por 2: 2/3 = 4/6."),
    q("EF06MA07-q13", "EF06MA07", 4, "Em ordem crescente, qual destas frações vem primeiro: 1/2, 2/5 ou 3/4?", "2/5",
      ["2/5", "1/2", "3/4"], "2/5 = 0,4; 1/2 = 0,5; 3/4 = 0,75."),
    # EF06MA08 · frações e decimais
    q("EF06MA08-q11", "EF06MA08", 1, "Qual decimal é igual a 1/2?", "0,5", ["0,5", "0,2", "1,2", "0,12"]),
    q("EF06MA08-q12", "EF06MA08", 2, "Qual decimal corresponde a 3/4?", "0,75", ["0,75", "0,34", "0,3", "0,7"]),
    q("EF06MA08-q13", "EF06MA08", 3, "Na reta numérica, qual destes números fica entre 1/4 e 1/2?", "0,3",
      ["0,3", "0,2", "0,6", "0,1"], "1/4 = 0,25 e 1/2 = 0,5; só 0,3 está entre eles."),
    # EF06MA10 · somar e subtrair frações
    q("EF06MA10-q11", "EF06MA10", 1, "Quanto é 2/7 + 3/7?", "5/7", ["5/7", "5/14", "6/7", "1/7"]),
    q("EF06MA10-q12", "EF06MA10", 3, "Quanto é 1/2 + 1/4?", "3/4", ["3/4", "2/6", "1/6", "2/4"],
      "1/2 = 2/4; 2/4 + 1/4 = 3/4."),
    q("EF06MA10-q13", "EF06MA10", 4, "Quanto é 5/6 − 1/3?", "1/2", ["1/2", "4/3", "4/6", "2/3"],
      "1/3 = 2/6; 5/6 − 2/6 = 3/6 = 1/2."),
    # EF06MA11 · operações com decimais
    q("EF06MA11-q11", "EF06MA11", 1, "Quanto é 2,5 + 1,3?", "3,8", ["3,8", "3,5", "4,8", "3,18"]),
    q("EF06MA11-q12", "EF06MA11", 2, "Quanto é 4,2 − 1,5?", "2,7", ["2,7", "3,3", "2,3", "3,7"]),
    q("EF06MA11-q13", "EF06MA11", 3, "Quanto é 0,4 × 3?", "1,2", ["1,2", "0,12", "12", "1,02"],
      "4 décimos vezes 3 são 12 décimos, ou seja, 1,2."),
    # EF06MA13 · porcentagem
    q("EF06MA13-q11", "EF06MA13", 1, "Quanto é 50% de 80?", "40", ["40", "50", "30", "8"]),
    q("EF06MA13-q12", "EF06MA13", 2, "Quanto é 10% de 250?", "25", ["25", "2,5", "10", "35"]),
    q("EF06MA13-q13", "EF06MA13", 3,
      "Um tênis de R$ 200 está com 15% de desconto. Quanto ele custa com o desconto, em reais?", "170",
      ["170", "185", "30", "150"], "15% de 200 = 30; 200 − 30 = 170."),
    # EF07MA03 · inteiros na reta
    q("EF07MA03-q11", "EF07MA03", 1, "Qual número é maior: −3 ou −8?", "−3", ["−3", "−8", "São iguais"],
      "Na reta, −3 fica à direita de −8."),
    q("EF07MA03-q12", "EF07MA03", 2, "Na reta numérica, qual destes números está à esquerda de −2?", "−5",
      ["−5", "0", "3", "−1"]),
    q("EF07MA03-q13", "EF07MA03", 3, "Qual é o oposto (simétrico) de −7?", "7", ["7", "−7", "0", "1/7"]),
    # EF07MA04 · operações com inteiros
    q("EF07MA04-q11", "EF07MA04", 1, "Quanto é −4 + 9?", "5", ["5", "−5", "13", "−13"]),
    q("EF07MA04-q12", "EF07MA04", 2, "Quanto é (−3) × (−6)?", "18", ["18", "−18", "9", "−9"],
      "Sinais iguais na multiplicação dão resultado positivo."),
    q("EF07MA04-q13", "EF07MA04", 3, "A temperatura era −2 °C e caiu 5 graus. Qual é a nova temperatura?", "−7 °C",
      ["−7 °C", "3 °C", "−3 °C", "7 °C"], "−2 − 5 = −7."),
    # EF07MA13 · variável e incógnita
    q("EF07MA13-q11", "EF07MA13", 1, "Se n é um número, qual expressão representa o dobro de n?", "2n",
      ["2n", "n + 2", "n²", "n/2"]),
    q("EF07MA13-q12", "EF07MA13", 2, "Qual é o valor de 3x + 1 quando x = 4?", "13", ["13", "8", "12", "7"],
      "3 × 4 + 1 = 13."),
    q("EF07MA13-q13", "EF07MA13", 3, "Qual expressão representa o triplo de um número menos 5?", "3x − 5",
      ["3x − 5", "3(x − 5)", "5 − 3x", "x³ − 5"]),
    # EF07MA17 · grandezas proporcionais
    q("EF07MA17-q11", "EF07MA17", 1, "Se 2 cadernos custam R$ 14, quanto custam 4 cadernos iguais, em reais?", "28",
      ["28", "16", "18", "21"]),
    q("EF07MA17-q12", "EF07MA17", 2, "Uma receita usa 3 ovos para 12 pães. Quantos ovos são necessários para 24 pães?", "6",
      ["6", "9", "4", "12"], "O número de pães dobrou, então os ovos também dobram."),
    q("EF07MA17-q13", "EF07MA17", 3,
      "Um carro percorre 180 km em 2 horas, sempre na mesma velocidade. Quantos km ele percorre em 5 horas?", "450",
      ["450", "360", "900", "400"], "São 90 km por hora; 90 × 5 = 450."),
    # EF07MA18 · equações do 1º grau
    q("EF07MA18-q11", "EF07MA18", 1, "Qual é a solução de x − 3 = 10?", "13", ["13", "7", "30", "−13"]),
    q("EF07MA18-q12", "EF07MA18", 2, "Qual é a solução de 2x = 18?", "9", ["9", "16", "20", "36"]),
    q("EF07MA18-q13", "EF07MA18", 3, "Qual é a solução de 3x + 4 = 19?", "5", ["5", "7", "15", "23/3"],
      "3x = 19 − 4 = 15; x = 15 ÷ 3 = 5."),
    # EF08MA08 · sistemas
    q("EF08MA08-q11", "EF08MA08", 2, "Se x + y = 10 e x − y = 2, quanto vale x?", "6", ["6", "4", "8", "5"],
      "Somando as equações: 2x = 12, então x = 6."),
    q("EF08MA08-q12", "EF08MA08", 3, "Se x + y = 7 e x = 2y + 1, quanto vale y?", "2", ["2", "3", "5", "1"],
      "2y + 1 + y = 7, então 3y = 6 e y = 2."),
    q("EF08MA08-q13", "EF08MA08", 4,
      "Num estacionamento há 10 veículos entre carros e motos, com 32 rodas no total. Quantos são carros?", "6",
      ["6", "4", "8", "5"], "Com c carros e 10 − c motos: 4c + 2(10 − c) = 32, então 2c = 12 e c = 6."),
    # EF09MA09 · equações do 2º grau
    q("EF09MA09-q11", "EF09MA09", 2, "Quais são as raízes de x² = 49?", "7 e −7", ["7 e −7", "7", "49 e −49", "−7"]),
    q("EF09MA09-q12", "EF09MA09", 3, "Quais são as raízes de x² − 5x + 6 = 0?", "2 e 3", ["2 e 3", "−2 e −3", "1 e 6", "5 e 6"],
      "Dois números com soma 5 e produto 6: 2 e 3."),
    q("EF09MA09-q13", "EF09MA09", 4, "Quantas raízes reais tem a equação x² + 4 = 0?", "Nenhuma",
      ["Nenhuma", "Uma", "Duas", "Infinitas"], "x² = −4 não tem solução real, porque um quadrado não é negativo."),
    # EF09MA06 · função
    q("EF09MA06-q11", "EF09MA06", 1, "Na função f(x) = x + 4, quanto vale f(3)?", "7", ["7", "12", "1", "34"]),
    q("EF09MA06-q12", "EF09MA06", 2, "Na função f(x) = 2x − 1, quanto vale f(5)?", "9", ["9", "10", "11", "4"]),
    q("EF09MA06-q13", "EF09MA06", 3,
      "Uma corrida de táxi custa R$ 5 mais R$ 2 por km. Qual função dá o preço p para x km?", "p = 5 + 2x",
      ["p = 5 + 2x", "p = 2 + 5x", "p = 7x", "p = 5x + 2x"]),
    # EF06MA16 · plano cartesiano
    q("EF06MA16-q11", "EF06MA16", 1, "No ponto (3, 5), qual é a coordenada x?", "3", ["3", "5", "8", "15"]),
    q("EF06MA16-q12", "EF06MA16", 2, "Qual destes pontos está sobre o eixo y?", "(0, 4)", ["(0, 4)", "(4, 0)", "(2, 2)", "(1, 3)"]),
    q("EF06MA16-q13", "EF06MA16", 3, "Partindo do ponto (2, 1) e andando 3 unidades para a direita, chega-se a qual ponto?",
      "(5, 1)", ["(5, 1)", "(2, 4)", "(5, 4)", "(−1, 1)"]),
    # EF06MA27 · ângulos
    q("EF06MA27-q11", "EF06MA27", 1, "Como se chama um ângulo de 90°?", "Reto", ["Reto", "Agudo", "Obtuso", "Raso"]),
    q("EF06MA27-q12", "EF06MA27", 2, "Como se classifica um ângulo de 120°?", "Obtuso", ["Obtuso", "Agudo", "Reto", "Raso"]),
    q("EF06MA27-q13", "EF06MA27", 3, "Quanto mede o menor ângulo entre os ponteiros de um relógio às 3 horas?", "90°",
      ["90°", "45°", "180°", "30°"]),
    # EF07MA24 · triângulos
    q("EF07MA24-q11", "EF07MA24", 1, "Quanto vale a soma dos ângulos internos de um triângulo?", "180°", ["180°", "360°", "90°", "270°"]),
    q("EF07MA24-q12", "EF07MA24", 2, "Um triângulo tem ângulos de 50° e 60°. Quanto mede o terceiro ângulo?", "70°",
      ["70°", "80°", "110°", "60°"], "180 − 50 − 60 = 70."),
    q("EF07MA24-q13", "EF07MA24", 3, "Com quais medidas de lado é possível montar um triângulo?", "3 cm, 4 cm e 5 cm",
      ["3 cm, 4 cm e 5 cm", "1 cm, 2 cm e 5 cm", "2 cm, 2 cm e 6 cm", "1 cm, 1 cm e 3 cm"],
      "Cada lado precisa ser menor que a soma dos outros dois: 5 < 3 + 4."),
    # EF09MA14 · Pitágoras
    q("EF09MA14-q11", "EF09MA14", 2, "Um triângulo retângulo tem catetos 3 e 4. Quanto mede a hipotenusa?", "5", ["5", "7", "12", "25"],
      "3² + 4² = 9 + 16 = 25, e a raiz de 25 é 5."),
    q("EF09MA14-q12", "EF09MA14", 3, "Um triângulo retângulo tem catetos 6 e 8. Quanto mede a hipotenusa?", "10", ["10", "14", "48", "100"],
      "6² + 8² = 36 + 64 = 100, e a raiz de 100 é 10."),
    q("EF09MA14-q13", "EF09MA14", 4,
      "Uma escada de 5 m está apoiada num muro, com o pé a 3 m da parede. A que altura ela toca o muro?", "4 m",
      ["4 m", "2 m", "8 m", "34 m"], "5² − 3² = 25 − 9 = 16, e a raiz de 16 é 4."),
    # EF06MA24 · medidas e conversões
    q("EF06MA24-q11", "EF06MA24", 1, "Quantos centímetros há em 2 metros?", "200", ["200", "20", "2 000", "0,02"]),
    q("EF06MA24-q12", "EF06MA24", 2, "Quantos gramas há em 1,5 kg?", "1 500", ["1 500", "150", "15", "15 000"]),
    q("EF06MA24-q13", "EF06MA24", 3, "Um filme começou às 14h40 e durou 1h35. A que horas terminou?", "16h15",
      ["16h15", "15h75", "16h05", "15h15"], "14h40 + 1h = 15h40; mais 35 minutos dá 16h15."),
    # EF07MA32 · área
    q("EF07MA32-q11", "EF07MA32", 1, "Qual é a área de um retângulo de 6 m por 4 m?", "24 m²", ["24 m²", "20 m²", "10 m²", "48 m²"]),
    q("EF07MA32-q12", "EF07MA32", 2, "Qual é a área de um quadrado de lado 7 cm?", "49 cm²", ["49 cm²", "28 cm²", "14 cm²", "21 cm²"]),
    q("EF07MA32-q13", "EF07MA32", 3, "Qual é a área de um triângulo de base 10 cm e altura 6 cm?", "30 cm²",
      ["30 cm²", "60 cm²", "16 cm²", "32 cm²"], "Base vezes altura dividido por 2: 10 × 6 ÷ 2 = 30."),
    # EF06MA30 · probabilidade simples
    q("EF06MA30-q11", "EF06MA30", 1, "Ao lançar uma moeda, qual é a probabilidade de sair cara?", "1/2", ["1/2", "1/4", "1", "2"]),
    q("EF06MA30-q12", "EF06MA30", 2, "Num dado comum de 6 faces, qual é a probabilidade de sair um número par?", "1/2",
      ["1/2", "1/6", "1/3", "2/3"], "São 3 pares (2, 4, 6) em 6 faces: 3/6 = 1/2."),
    q("EF06MA30-q13", "EF06MA30", 3, "Uma urna tem 3 bolas azuis e 7 vermelhas. Qual é a probabilidade de tirar uma azul?", "3/10",
      ["3/10", "3/7", "7/10", "1/3"]),
    # EF08MA22 · princípio multiplicativo
    q("EF08MA22-q11", "EF08MA22", 2, "Com 3 camisetas e 2 bermudas, quantas combinações de roupa diferentes dá para montar?", "6",
      ["6", "5", "9", "8"], "3 × 2 = 6."),
    q("EF08MA22-q12", "EF08MA22", 3, "Quantos números de dois algarismos diferentes dá para formar com 1, 2 e 3?", "6",
      ["6", "9", "3", "5"], "3 escolhas para o primeiro algarismo e 2 para o segundo: 3 × 2 = 6."),
    q("EF08MA22-q13", "EF08MA22", 4, "Lançando duas moedas, qual é a probabilidade de saírem duas caras?", "1/4",
      ["1/4", "1/2", "1/3", "3/4"], "Os resultados possíveis são 4 (cara-cara, cara-coroa, coroa-cara, coroa-coroa)."),
    # EF07MA35 · média
    q("EF07MA35-q11", "EF07MA35", 1, "Qual é a média de 2, 4 e 6?", "4", ["4", "6", "12", "3"], "(2 + 4 + 6) ÷ 3 = 4."),
    q("EF07MA35-q12", "EF07MA35", 2, "As notas de Ana foram 7, 8 e 9. Qual é a média?", "8", ["8", "7", "24", "9"]),
    q("EF07MA35-q13", "EF07MA35", 3, "A média de 4 números é 5. Qual é a soma desses números?", "20", ["20", "9", "5", "1,25"],
      "Média vezes quantidade: 5 × 4 = 20."),
]

LP = [
    # EF67LP28 · compreensão de narrativas
    q("EF67LP28-q11", "EF67LP28", 2,
      "Lia acordou cedo, pegou a mochila e correu até o ponto. O ônibus já tinha passado. Por que Lia correu?",
      "Para não perder o ônibus",
      ["Para não perder o ônibus", "Para chegar ao jantar", "Porque o ônibus quebrou", "Para buscar a mochila"]),
    q("EF67LP28-q12", "EF67LP28", 3,
      "“Marta guardou o guarda-chuva molhado e tirou as botas sujas de lama.” O que se pode concluir?",
      "Estava chovendo", ["Estava chovendo", "Era noite", "Marta estava doente", "Marta foi à praia"]),
    # EF69LP47 · elementos da narrativa
    q("EF69LP47-q11", "EF69LP47", 1, "Em “Eu nunca tinha visto um mar tão azul”, o narrador é:",
      "Personagem, em 1ª pessoa", ["Personagem, em 1ª pessoa", "Observador, em 3ª pessoa", "Onisciente, em 3ª pessoa", "Não há narrador"]),
    q("EF69LP47-q12", "EF69LP47", 2, "Em “Naquela manhã fria, na pequena vila”, quais elementos da narrativa aparecem?",
      "Tempo e espaço", ["Tempo e espaço", "Clímax", "Desfecho", "Discurso direto"]),
    # EF69LP03 · fato central da notícia
    q("EF69LP03-q11", "EF69LP03", 1, "Título: “Chuva forte alaga ruas do centro de Belém”. Qual é o fato central?",
      "A chuva alagou ruas do centro", ["A chuva alagou ruas do centro", "Belém é uma cidade grande", "Vai chover amanhã", "As ruas foram reformadas"]),
    q("EF69LP03-q12", "EF69LP03", 3, "Em uma notícia, o primeiro parágrafo (o lide) costuma informar:",
      "O que aconteceu, com quem, quando e onde",
      ["O que aconteceu, com quem, quando e onde", "A opinião do jornalista", "O fim da história", "Uma piada sobre o fato"]),
    # EF69LP05 · humor e ironia
    q("EF69LP05-q11", "EF69LP05", 2, "Depois de tirar zero na prova, João diz: “Que nota maravilhosa!”. A fala é:",
      "Irônica", ["Irônica", "Literal", "Científica", "Um elogio sincero"]),
    q("EF69LP05-q12", "EF69LP05", 3, "Uma charge costuma:", "Criticar um fato atual com humor",
      ["Criticar um fato atual com humor", "Explicar uma receita", "Contar a vida de alguém", "Listar dados de uma pesquisa"]),
    # EF89LP04 · tese e argumentos
    q("EF89LP04-q11", "EF89LP04", 2,
      "“As escolas deveriam ter mais aulas de educação física, porque o exercício melhora a atenção.” Qual é a tese?",
      "As escolas deveriam ter mais aulas de educação física",
      ["As escolas deveriam ter mais aulas de educação física", "O exercício melhora a atenção", "As escolas têm aulas", "A atenção é importante"]),
    q("EF89LP04-q12", "EF89LP04", 3,
      "“As escolas deveriam ter mais aulas de educação física, porque o exercício melhora a atenção.” Qual é o argumento?",
      "O exercício melhora a atenção",
      ["O exercício melhora a atenção", "As escolas deveriam ter mais aulas de educação física", "As aulas são longas", "Os alunos não gostam de esporte"]),
    # EF69LP07 · adequação ao gênero
    q("EF69LP07-q11", "EF69LP07", 1, "Para chamar os colegas para a festa da turma, o gênero mais adequado é:", "Convite",
      ["Convite", "Notícia", "Receita", "Artigo de opinião"]),
    q("EF69LP07-q12", "EF69LP07", 2, "Num e-mail para a diretora da escola, qual saudação é mais adequada?", "Prezada diretora,",
      ["Prezada diretora,", "E aí, beleza?", "Fala, chefia!", "Oi, sumida!"]),
    # EF69LP08 · revisão
    q("EF69LP08-q11", "EF69LP08", 1, "Qual frase está escrita de acordo com a norma-padrão?", "Nós fomos ao parque.",
      ["Nós fomos ao parque.", "Nós fomo ao parque.", "Nós foi ao parque.", "Nós vai ao parque."]),
    q("EF69LP08-q12", "EF69LP08", 2, "Ao revisar “O menino, correu muito.”, o que deve ser corrigido?",
      "Tirar a vírgula entre o sujeito e o verbo",
      ["Tirar a vírgula entre o sujeito e o verbo", "Trocar “menino” por “meninos”", "Pôr ponto de exclamação", "Trocar “correu” por “corre”"]),
    # EF69LP53 · leitura em voz alta
    q("EF69LP53-q11", "EF69LP53", 1, "Ao ler em voz alta uma frase terminada em ponto de interrogação, a entonação deve:",
      "Subir no final, como numa pergunta",
      ["Subir no final, como numa pergunta", "Descer, como numa afirmação", "Ficar igual do início ao fim", "Parar no meio da frase"]),
    q("EF69LP53-q12", "EF69LP53", 2, "Para ler um poema em voz alta com expressividade, é importante:",
      "Respeitar o ritmo e as pausas dos versos",
      ["Respeitar o ritmo e as pausas dos versos", "Ler o mais rápido possível", "Ignorar a pontuação", "Ler sem olhar o texto"]),
    # EF67LP32 · ortografia
    q("EF67LP32-q11", "EF67LP32", 1, "Qual palavra está escrita corretamente?", "exceção", ["exceção", "esseção", "excessão", "exeção"]),
    q("EF67LP32-q12", "EF67LP32", 2, "Qual palavra está escrita corretamente?", "pesquisar", ["pesquisar", "pesquizar", "pescisar", "pesquissar"]),
    # EF67LP33 · pontuação
    q("EF67LP33-q11", "EF67LP33", 1, "Qual frase usa a vírgula corretamente?", "Comprei arroz, feijão e milho.",
      ["Comprei arroz, feijão e milho.", "Comprei, arroz feijão e milho.", "Comprei arroz feijão, e milho.", "Comprei arroz feijão e, milho."]),
    q("EF67LP33-q12", "EF67LP33", 2, "Qual sinal completa melhor a frase “Que dia lindo_”?", "!", ["!", ",", ";", ":"]),
    # EF06LP04 · classes de palavras
    q("EF06LP04-q11", "EF06LP04", 1, "Em “A menina alegre cantou”, qual palavra é um adjetivo?", "alegre",
      ["alegre", "menina", "cantou", "A"]),
    q("EF06LP04-q12", "EF06LP04", 2, "Em “Os pássaros voam alto”, qual palavra é um verbo?", "voam", ["voam", "pássaros", "Os", "alto"]),
    # EF07LP06 · concordância
    q("EF07LP06-q11", "EF07LP06", 1, "Qual frase está de acordo com a norma-padrão?", "Os meninos chegaram cedo.",
      ["Os meninos chegaram cedo.", "Os menino chegaram cedo.", "Os meninos chegou cedo.", "O meninos chegaram cedo."]),
    q("EF07LP06-q12", "EF07LP06", 2, "Qual frase está de acordo com a norma-padrão?", "Faltam dois dias para as férias.",
      ["Faltam dois dias para as férias.", "Falta dois dias para as férias.", "Faltam dois dia para as férias.", "Falta dois dia para as férias."]),
    # EF08LP06 · termos da oração
    q("EF08LP06-q11", "EF08LP06", 1, "Em “O cachorro latiu a noite toda”, qual é o sujeito?", "O cachorro",
      ["O cachorro", "latiu", "a noite toda", "toda"]),
    q("EF08LP06-q12", "EF08LP06", 2, "Em “Maria comprou um livro”, qual é o objeto direto?", "um livro",
      ["um livro", "Maria", "comprou", "Maria comprou"]),
    # EF09LP08 · conjunções
    q("EF09LP08-q11", "EF09LP08", 1, "Em “Estudei muito, mas não passei”, a palavra “mas” indica:", "Oposição",
      ["Oposição", "Adição", "Causa", "Conclusão"]),
    q("EF09LP08-q12", "EF09LP08", 2, "Em “Fiquei em casa porque estava chovendo”, a palavra “porque” indica:", "Causa",
      ["Causa", "Oposição", "Tempo", "Comparação"]),
    # EF67LP38 · figuras de linguagem
    q("EF67LP38-q11", "EF67LP38", 1, "“Seus olhos são duas estrelas” é exemplo de:", "Metáfora",
      ["Metáfora", "Hipérbole", "Onomatopeia", "Ironia"]),
    q("EF67LP38-q12", "EF67LP38", 2, "“Já te disse isso um milhão de vezes” é exemplo de:", "Hipérbole",
      ["Hipérbole", "Metáfora", "Comparação", "Personificação"]),
    # EF69LP55 · variedades linguísticas
    q("EF69LP55-q11", "EF69LP55", 1, "As palavras mandioca, aipim e macaxeira mostram:", "Variação regional da língua",
      ["Variação regional da língua", "Erros de português", "Palavras estrangeiras", "Gírias da internet"]),
    q("EF69LP55-q12", "EF69LP55", 2, "Rir do jeito de falar de alguém de outra região é um exemplo de:", "Preconceito linguístico",
      ["Preconceito linguístico", "Variação histórica", "Norma-padrão", "Linguagem formal"]),
]
