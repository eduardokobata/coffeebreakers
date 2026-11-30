"""Smoke test ponta a ponta contra a API no ar (make up && make smoke).

Cria uma criança nova (para não mexer nas contas da demo) e percorre:
portão de consentimento -> turma -> nivelamento -> estudo/diagnóstico -> minijogo ->
tarefa do professor -> relatórios (3 visões + PDF) -> revisão -> retirada do consentimento.
"""

import os
import sys
import time

import httpx

BASE = os.environ.get("SMOKE_BASE", "http://localhost:8000")
client = httpx.Client(base_url=BASE, timeout=60)
failures = 0


def step(name: str, ok: bool, detail: str = "") -> None:
    global failures
    failures += not ok
    print(f"{'✓' if ok else '✗'} {name}{f' — {detail}' if detail else ''}")


def login(email: str, password: str = "demo123") -> dict:
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    res.raise_for_status()
    return {"Authorization": f"Bearer {res.json()['token']}"}


def any_answer(question: dict) -> str:
    return question["options"][0] if question.get("options") else "1"


def main() -> int:
    step("API no ar", client.get("/api/health").json()["status"] == "ok")
    stamp = int(time.time())
    rita, admin, prof = login("rita@familia.demo"), login("admin@escola.demo"), login("prof.ana@escola.demo")

    email = f"smoke{stamp}@aluno.demo"
    child = client.post("/api/professor/alunos", headers=prof,
                        json={"name": f"Teste Smoke {stamp}", "email": email, "password": "segredo1", "grade": 6,
                              "guardian_email": "rita@familia.demo"}).json()
    sid = child["id"]
    step("professor cadastra o aluno vinculado ao responsável (sem consentimento)", child["consent"] is False)
    kid = login(email, "segredo1")
    res = client.get(f"/api/alunos/{sid}/progresso", headers=kid)
    step("sem consentimento: dados não são tratados", res.status_code == 403, res.json()["detail"]["code"])
    res = client.post("/api/admin/turmas/turma-6a/alunos", headers=admin, json={"student_email": email})
    step("sem consentimento: escola não matricula", res.status_code == 403)

    client.post(f"/api/responsavel/filhos/{sid}/consentimento", headers=rita).raise_for_status()
    res = client.post("/api/admin/turmas/turma-6a/alunos", headers=admin, json={"student_email": email})
    step("com consentimento: admin adiciona à turma", res.status_code == 201)

    state = client.post("/api/nivelamento/iniciar", headers=kid, json={"rapido": True}).json()
    answered = 0
    while state.get("question"):
        out = client.post("/api/nivelamento/responder", headers=kid,
                          json={"question_id": state["question"]["id"], "response": any_answer(state["question"])}).json()
        state, answered = out["state"], answered + 1
    step("nivelamento rápido concluído", state["status"] == "concluido", f"{answered} questões")

    kinds = []
    for _ in range(8):
        act = client.get("/api/estudo/proximo", headers=kid).json()
        kinds.append(act["kind"])
        if act["kind"] not in ("questao", "sondagem", "revisao", "retorno"):
            break
        res = client.post("/api/estudo/responder", headers=kid, json={
            "question_id": act["question"]["id"], "response": "999", "context": act["context"]})
        if res.status_code != 200:
            step("resposta de estudo", False, res.text)
            break
    diag = any(k in ("sondagem", "revisao", "retorno") for k in kinds)
    step("ciclo de estudo (questão → correção → BKT)", "questao" in kinds,
         " → ".join(kinds) + (" · diagnóstico aberto" if diag else " · sem diagnóstico (erros em habilidades sem pré-requisitos)"))

    games = [g for g in client.get("/api/minijogos", headers=kid).json() if g["available"]]
    if games:
        g = games[0]
        game = client.post("/api/minijogos/iniciar", headers=kid,
                           json={"template_id": g["template_id"], "mode": g["mode"], "node_id": g["node_id"]}).json()
        done = client.post(f"/api/minijogos/{game['session_id']}/finalizar", headers=kid, json={"submission": {}}).json()
        ch = client.post(f"/api/minijogos/{game['session_id']}/desafio", headers=kid,
                         json={"response": any_answer(done["challenge"])})
        step("minijogo + desafio final", ch.status_code == 200, f"{g['title']} · placar {done['score']:.2f}")
    else:
        step("minijogo + desafio final", False, "nenhum jogo liberado")

    hw = client.post("/api/professor/tarefas", headers=prof, json={
        "title": f"Smoke {stamp}", "student_ids": [sid],
        "items": [{"stem": "Quanto é 1/2 + 1/4?", "kind": "numerica", "answer": "3/4", "difficulty": 3,
                   "skills": [{"node_id": "EF06MA10", "weight": 2}, {"node_id": "EF06MA07", "weight": 1}]}],
    })
    step("professor cria tarefa (gabarito do professor, pesos 2/1)", hw.status_code == 201, hw.text[:120] if hw.status_code != 201 else "")
    if hw.status_code == 201:
        hw = hw.json()
        res = client.post(f"/api/aluno/tarefas/{hw['id']}/itens/{hw['questions'][0]['id']}/responder", headers=kid,
                          json={"response": "0,75"}).json()
        step("aluno responde a tarefa e o BKT usa os pesos", res["correct"] and len(res["updates"]) == 2)

    views = {}
    for who, headers in (("aluno", kid), ("responsavel", rita), ("professor", prof)):
        r = client.get(f"/api/relatorios/{sid}", headers=headers).json()
        views[who] = r
        step(f"relatório · visão {who}", r["audience"] == who and bool(r["text"]), r["generator"])
    pdf = client.get(f"/api/relatorios/{sid}/pdf", headers=rita)
    step("PDF do relatório", pdf.content.startswith(b"%PDF"), f"{len(pdf.content)} bytes")

    rev = prof  # a revisão de conteúdo é do professor
    q = client.get("/api/revisao/fila", headers=rev).json()
    step("fila de revisão", "content" in q, f"{q['counts']}")
    m = client.get("/api/metricas/engajamento", headers=rev).json()
    step("métricas do piloto", len(m["weekly_active"]) == 4)

    out = client.delete(f"/api/responsavel/filhos/{sid}/consentimento", headers=rita).json()
    step("retirada do consentimento tira a criança da turma", out["removed_from_classes"] == 1)
    res = client.get(f"/api/relatorios/{sid}", headers=rita)
    step("sem consentimento: relatórios bloqueados de novo", res.status_code == 403)

    print(f"\n{'OK' if not failures else f'{failures} FALHA(S)'} — smoke test contra {BASE}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
