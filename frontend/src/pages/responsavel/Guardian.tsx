import { useState } from "react";
import { Link, useParams } from "react-router-dom";

import { api, ApiError } from "../../api";
import { useAuth } from "../../auth";
import { ReportCard } from "../../components/ReportCard";
import { StudentOverview } from "../../components/StudentOverview";
import { Button, Card, ErrorBox, Spinner } from "../../components/ui";
import { useApi } from "../../hooks";
import type { ConsentTerms, StudentSummary, WhatsAppContact, WhatsAppPairingCode } from "../../types";

function ConsentPanel({ child, onChange }: { child: StudentSummary; onChange: () => void }) {
  const terms = useApi<ConsentTerms>("/api/responsavel/termos");
  const [agree, setAgree] = useState(false);
  const [busy, setBusy] = useState(false);
  const [confirmRevoke, setConfirmRevoke] = useState(false);
  const first = child.name.split(" ")[0];

  const act = async (method: "POST" | "DELETE") => {
    setBusy(true);
    try {
      await api(`/api/responsavel/filhos/${child.id}/consentimento`, { method });
      onChange();
    } finally {
      setBusy(false);
      setConfirmRevoke(false);
    }
  };

  if (child.consent)
    return (
      <div className="mt-3 rounded-xl bg-green-50 p-3 text-sm text-green-900">
        ✓ Autorização ativa. {first} pode estudar e participar de turmas.
        {!confirmRevoke ? (
          <button className="ml-2 text-xs text-slate-600 underline" onClick={() => setConfirmRevoke(true)}>
            Retirar autorização
          </button>
        ) : (
          <div className="mt-2 rounded-lg bg-surface p-2 text-slate-800">
            Ao retirar, o app para de usar os dados de {first}, que também sai das turmas. Confirmar?
            <div className="mt-2 flex gap-2">
              <Button variant="secondary" disabled={busy} onClick={() => act("DELETE")}>
                Sim, retirar
              </Button>
              <Button variant="ghost" onClick={() => setConfirmRevoke(false)}>
                Cancelar
              </Button>
            </div>
          </div>
        )}
      </div>
    );

  return (
    <div className="mt-3 space-y-2 rounded-xl border border-amber-200 bg-amber-50 p-3 text-sm">
      <p className="font-medium text-amber-950">
        {first} ainda não pode estudar: falta a sua autorização. Nenhum dado de {first} é usado até lá.
      </p>
      {terms.data && (
        <div className="rounded-lg bg-surface p-3 text-slate-700">
          <div className="font-semibold text-slate-900">{terms.data.title}</div>
          <ul className="mt-1 list-disc space-y-1 pl-5 text-xs">
            {terms.data.items.map((t) => (
              <li key={t}>{t}</li>
            ))}
          </ul>
        </div>
      )}
      <label className="flex items-start gap-2 text-slate-800">
        <input type="checkbox" checked={agree} onChange={(e) => setAgree(e.target.checked)} className="mt-1" />
        Li e autorizo o uso dos dados de {first} para estudo no app.
      </label>
      <Button disabled={!agree || busy} onClick={() => act("POST")}>
        Autorizar
      </Button>
    </div>
  );
}

export function GuardianHome() {
  const { data, error, loading, reload } = useApi<StudentSummary[]>("/api/responsavel/filhos");
  if (loading) return <Spinner />;
  if (error || !data) return <ErrorBox message={error?.message ?? "Erro"} />;
  return (
    <div className="m-stagger space-y-4">
      <h1 className="text-xl font-bold">Meus filhos</h1>
      {data.map((c) => (
        <Card key={c.id}>
          <div className="flex items-start justify-between gap-2">
            <div>
              <div className="text-lg font-semibold">{c.name}</div>
              <div className="text-sm text-slate-600">
                {c.grade}º ano · {c.school_id ? "estuda com a escola" : "estuda por conta própria"}
              </div>
            </div>
            {c.consent && (
              <Link to={`/responsavel/filhos/${c.id}`}>
                <Button variant="secondary">Ver progresso</Button>
              </Link>
            )}
          </div>
          <ConsentPanel child={c} onChange={reload} />
          {c.consent && <WhatsAppPanel child={c} />}
        </Card>
      ))}
      <HowChildrenAppear empty={data.length === 0} />
    </div>
  );
}

function WhatsAppPanel({ child }: { child: StudentSummary }) {
  const endpoint = `/api/responsavel/filhos/${child.id}/whatsapp`;
  const contact = useApi<WhatsAppContact>(endpoint);
  const [phone, setPhone] = useState("");
  const [pairing, setPairing] = useState<WhatsAppPairingCode | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (contact.loading) return <p className="mt-3 text-xs text-slate-500">Consultando WhatsApp…</p>;
  if (contact.error || !contact.data) return <ErrorBox message={contact.error?.message ?? "Não foi possível consultar o WhatsApp."} />;

  const savePhone = async () => {
    setBusy(true);
    setError(null);
    try {
      await api<WhatsAppContact>(endpoint, { method: "PUT", body: { phone } });
      setPhone("");
      setPairing(null);
      await contact.reload();
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Verifique o número informado.");
    } finally {
      setBusy(false);
    }
  };

  const generateCode = async () => {
    setBusy(true);
    setError(null);
    try {
      setPairing(await api<WhatsAppPairingCode>(`${endpoint}/pareamento`, { method: "POST" }));
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Não foi possível gerar o código.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="mt-3 rounded-xl border border-emerald-200 bg-emerald-50 p-3 text-sm text-emerald-950">
      <div className="font-semibold">Estudo pelo WhatsApp</div>
      {!contact.data.configured ? (
        <>
          <p className="mt-1 text-xs">Informe o número da criança com código do país. Ela iniciará a vinculação pelo próprio WhatsApp.</p>
          <div className="mt-2 flex flex-col gap-2 sm:flex-row">
            <input className="rounded-lg border border-emerald-300 bg-surface px-3 py-2 text-sm" placeholder="+55 91 99999-9999" value={phone} onChange={(e) => setPhone(e.target.value)} />
            <Button disabled={busy || !phone.trim()} onClick={savePhone}>Salvar número</Button>
          </div>
        </>
      ) : (
        <>
          <p className="mt-1 text-xs">Número cadastrado: {contact.data.phone}. Estado: {contact.data.status === "vinculado" ? "vinculado" : "aguardando a criança"}.</p>
          {contact.data.status !== "vinculado" && <Button className="mt-2" disabled={busy} onClick={generateCode}>Gerar código de vinculação</Button>}
          <button
            className="ml-2 text-xs underline"
            disabled={busy}
            onClick={async () => {
              setBusy(true);
              try {
                await api(endpoint, { method: "DELETE" });
                setPairing(null);
                await contact.reload();
              } finally {
                setBusy(false);
              }
            }}
          >
            Desvincular
          </button>
        </>
      )}
      {pairing && (
        <div className="mt-3 rounded-lg bg-surface p-3 text-slate-800">
          <p>Peça para {child.name.split(" ")[0]} enviar no WhatsApp:</p>
          <code className="mt-1 block rounded bg-slate-100 p-2 text-base font-bold">{pairing.instruction}</code>
          <p className="mt-1 text-xs text-slate-500">Código válido até {new Date(pairing.expires_at).toLocaleTimeString("pt-BR", { hour: "2-digit", minute: "2-digit" })}.</p>
        </div>
      )}
      {error && <div className="mt-2"><ErrorBox message={error} /></div>}
    </div>
  );
}

/** O responsável não cria contas: explica como um filho passa a aparecer nesta lista. */
function HowChildrenAppear({ empty }: { empty: boolean }) {
  const { me } = useAuth();
  return (
    <section className={`rounded-2xl border border-line p-4 text-sm leading-relaxed text-ink-muted ${empty ? "bg-surface" : ""}`}>
      <h2 className="font-semibold text-ink">{empty ? "Nenhum filho vinculado ainda" : "Incluir outro filho"}</h2>
      <p className="mt-1">
        O professor cadastra o aluno com o seu e-mail, ou o próprio aluno cria a conta informando{" "}
        <span className="font-medium text-ink">{me?.user.email}</span>. A conta aparece aqui esperando a sua autorização.
      </p>
    </section>
  );
}

export function GuardianChild() {
  const { id } = useParams();
  return (
    <div className="space-y-3">
      <Link to="/responsavel" className="text-sm text-primary-strong">
        ← Meus filhos
      </Link>
      <ReportCard studentId={id!} />
      <StudentOverview studentId={id!} audience="responsavel" />
      <Card className="text-sm text-slate-600">
        <h2 className="mb-1 font-semibold text-slate-900">Sobre os rótulos do conteúdo</h2>
        Cada explicação mostra de onde veio: <strong>Aprovado</strong> (conferido pela equipe),{" "}
        <strong>Gerado por IA, pode conter erros</strong>, <strong>Gerado por IA e validado por um profissional</strong> ou{" "}
        <strong>Conteúdo do professor</strong>. Se algo parecer errado, há um botão para avisar a equipe.
      </Card>
    </div>
  );
}
