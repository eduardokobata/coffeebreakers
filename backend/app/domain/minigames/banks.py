"""Bancos curados para os minijogos de Língua Portuguesa.

Correção linguística não é verificável por código como uma conta; por isso as
variações de LP sorteiam itens destes bancos curados (aprovados pela equipe), e
a autoverificação confere que cada item usado pertence ao banco com o rótulo certo.
"""

WORD_CLASSES: dict[str, str] = {
    "correr": "verbo", "estudar": "verbo", "pular": "verbo", "escrever": "verbo", "sorrir": "verbo",
    "dançar": "verbo", "pensar": "verbo", "brincar": "verbo",
    "casa": "substantivo", "escola": "substantivo", "cachorro": "substantivo", "livro": "substantivo",
    "cidade": "substantivo", "amizade": "substantivo", "janela": "substantivo",
    "bonito": "adjetivo", "alegre": "adjetivo", "rápido": "adjetivo", "azul": "adjetivo",
    "gentil": "adjetivo", "enorme": "adjetivo", "curioso": "adjetivo",
}

FIGURES: dict[str, list[str]] = {
    "comparação": ["Ela é rápida como um raio.", "Forte como um touro.", "Leve feito uma pena."],
    "metáfora": ["Aquele aluno é uma enciclopédia.", "Seus olhos são duas estrelas.", "A vida é uma viagem."],
    "personificação": ["O vento cantava na janela.", "A lua sorria para nós.", "O relógio reclamava da hora."],
    "hipérbole": ["Já te disse um milhão de vezes!", "Chorei um rio de lágrimas.", "Morri de rir."],
}

# (grafia correta, grafia incorreta comum)
SPELLING: list[tuple[str, str]] = [
    ("exceção", "esceção"), ("pesquisa", "pesquiza"), ("análise", "análize"), ("paralisar", "paralizar"),
    ("cansaço", "cançaço"), ("hesitar", "exitar"), ("através", "atravéz"), ("mexer", "mecher"),
    ("enxergar", "enchergar"), ("ascensão", "acensão"), ("jeito", "geito"), ("atrás", "atráz"),
    ("obsessão", "obseção"), ("chuchu", "xuxu"), ("beleza", "belesa"), ("privilégio", "previlégio"),
]

SECRET_WORDS: dict[str, str] = {
    "exceção": "Aquilo que foge à regra.",
    "pesquisa": "Busca de informações sobre um assunto.",
    "análise": "Exame cuidadoso de alguma coisa.",
    "cansaço": "Sensação de quem precisa descansar.",
    "enxergar": "Ver com os olhos.",
    "ascensão": "O ato de subir.",
    "através": "Passando de um lado para o outro.",
    "hesitar": "Ficar em dúvida antes de agir.",
    "mexer": "Pôr em movimento.",
    "jeito": "Modo de fazer alguma coisa.",
    "beleza": "Qualidade do que é belo.",
    "chuchu": "Legume verde, de casca enrugada.",
}
