import { ApiError } from "../api";

/** Regras de formulário compartilhadas com o backend (app/services/accounts.py). */
export const EMAIL_RE = /^[^@\s]+@[^@\s]+\.[^@\s]{2,}$/;
export const PASSWORD_MIN = 8;
export const GRADES = [1, 2, 3, 4, 5, 6, 7, 8, 9];

export const gradeOptions = (placeholder?: string) => [
  ...(placeholder ? [{ value: "", label: placeholder }] : []),
  ...GRADES.map((g) => ({ value: String(g), label: `${g}º ano · ${g <= 5 ? "Fundamental I" : "Fundamental II"}` })),
];

export function checkName(v: string): string | null {
  return v.trim().split(/\s+/).join(" ").length < 3 ? "Escreva o nome completo." : null;
}

export function checkEmail(v: string, empty = "Informe o e-mail."): string | null {
  if (!v.trim()) return empty;
  return EMAIL_RE.test(v.trim()) ? null : "Digite um e-mail válido, como nome@exemplo.com.";
}

export function checkNewPassword(v: string): string | null {
  if (!v) return "Crie uma senha.";
  return v.length < PASSWORD_MIN || !/[A-Za-z]/.test(v) || !/\d/.test(v)
    ? "Use pelo menos 8 caracteres, com letras e números."
    : null;
}

/* Data de nascimento: mesmas regras de app/domain/age.py. */
export const ADULT_MIN_AGE = 18;

/** Hoje no formato do <input type="date"> (data local). */
export function todayIso(): string {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}

export function ageOn(birthIso: string, todayIsoValue = todayIso()): number {
  const [by, bm, bd] = birthIso.split("-").map(Number);
  const [ty, tm, td] = todayIsoValue.split("-").map(Number);
  return ty - by - (tm < bm || (tm === bm && td < bd) ? 1 : 0);
}

/** `adult`: responsável, professor e equipe precisam ter 18 anos ou mais. */
export function checkBirthDate(v: string, adult: boolean, adultMessage = "É preciso ter 18 anos ou mais para criar esta conta."): string | null {
  if (!v) return "Informe a data de nascimento.";
  if (!/^\d{4}-\d{2}-\d{2}$/.test(v)) return "Informe uma data válida, como 25/03/2014.";
  if (v > todayIso()) return "A data de nascimento não pode estar no futuro.";
  const age = ageOn(v);
  if (age > 120) return "Confira o ano da data de nascimento.";
  if (adult && age < ADULT_MIN_AGE) return adultMessage;
  if (!adult && age < 4) return "Confira a data de nascimento.";
  return null;
}

/** "1988-04-12" → "12/04/1988". */
export function formatBirthDate(iso: string | null | undefined): string {
  if (!iso) return "Não informada";
  const [y, m, d] = iso.split("-");
  return `${d}/${m}/${y}`;
}

/** Códigos de erro do backend que pertencem a um campo do formulário. */
export const FIELD_BY_CODE: Record<string, string> = {
  nome_invalido: "name",
  email_invalido: "email",
  email_em_uso: "email",
  senha_fraca: "password",
  ano_invalido: "grade",
  responsavel_invalido: "guardian_email",
  responsavel_nao_encontrado: "guardian_email",
  nascimento_invalido: "birth_date",
  menor_de_idade: "birth_date",
};

/** Mensagem amigável para erros fora de campo, sem detalhes internos. */
export function formErrorMessage(err: unknown, fallback: string): string {
  if (!(err instanceof ApiError) || err.status === 0) return "Não foi possível conectar. Verifique a internet e tente de novo.";
  if (err.status >= 500) return "O serviço está indisponível agora. Tente de novo em instantes.";
  return fallback;
}
