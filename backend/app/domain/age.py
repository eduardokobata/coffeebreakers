"""Data de nascimento e idade mínima por cargo (regra pura, sem banco).

- Toda conta informa a data de nascimento no cadastro, e ela não é editada depois.
- Responsável, professor e equipe da escola são cargos de adulto: 18 anos ou mais.
- Aluno: só se confere se a data é plausível (o Marco é para o Ensino Fundamental,
  mas a idade do aluno não bloqueia o cadastro).
"""

from datetime import date

ADULT_MIN_AGE = 18
STUDENT_MIN_AGE = 4
MAX_AGE = 120
ADULT_ROLES = frozenset({"responsavel", "professor", "admin_escola"})
_UNDERAGE = {
    "responsavel": "É preciso ter 18 anos ou mais para ser responsável. Se você é estudante, crie a conta como aluno.",
    "professor": "A conta de professor é só para maiores de 18 anos.",
    "admin_escola": "A conta da equipe da escola é só para maiores de 18 anos.",
}


class BirthDateError(ValueError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def parse_birth_date(value: str | None) -> date:
    if not value or not value.strip():
        raise BirthDateError("nascimento_invalido", "Informe a data de nascimento.")
    try:
        return date.fromisoformat(value.strip())
    except ValueError:
        raise BirthDateError("nascimento_invalido", "Informe uma data válida, como 25/03/2014.") from None


def age_on(birth: date, today: date) -> int:
    return today.year - birth.year - ((today.month, today.day) < (birth.month, birth.day))


def check_birth_date(birth: date, role: str, today: date) -> date:
    if birth > today:
        raise BirthDateError("nascimento_invalido", "A data de nascimento não pode estar no futuro.")
    age = age_on(birth, today)
    if age > MAX_AGE:
        raise BirthDateError("nascimento_invalido", "Confira o ano da data de nascimento.")
    if role in ADULT_ROLES and age < ADULT_MIN_AGE:
        raise BirthDateError("menor_de_idade", _UNDERAGE[role])
    if role == "aluno" and age < STUDENT_MIN_AGE:
        raise BirthDateError("nascimento_invalido", "Confira a data de nascimento do aluno.")
    return birth
