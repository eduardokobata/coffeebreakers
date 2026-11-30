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

/** Códigos de erro do backend que pertencem a um campo do formulário. */
export const FIELD_BY_CODE: Record<string, string> = {
  nome_invalido: "name",
  email_invalido: "email",
  email_em_uso: "email",
  senha_fraca: "password",
  ano_invalido: "grade",
  responsavel_invalido: "guardian_email",
  responsavel_nao_encontrado: "guardian_email",
};

/** Mensagem amigável para erros fora de campo, sem detalhes internos. */
export function formErrorMessage(err: unknown, fallback: string): string {
  if (!(err instanceof ApiError) || err.status === 0) return "Não foi possível conectar. Verifique a internet e tente de novo.";
  if (err.status >= 500) return "O serviço está indisponível agora. Tente de novo em instantes.";
  return fallback;
}
