"""Redator de relatórios: fatos, três visões, validador factual, lote diário e PDF (seed completo)."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app import db as dbmod
from app import llm
from app.agents import redator
from app.domain.report_templates import Audience
from app.llm.base import LLMUnavailable
from app.main import app
from app.models import AuditLog, Report
from app.seed.run import seed_all
from tests.integration.conftest import fresh_schema


@pytest.fixture(scope="module")
def full():
    fresh_schema()
    with dbmod.SessionLocal() as s:
        seed_all(s, simulate=True)
    client = TestClient(app)

    def login(email):
        res = client.post("/api/auth/login", json={"email": email, "password": "demo123"})
        return {"Authorization": f"Bearer {res.json()['token']}"}

    return client, login


def test_seed_runs_the_daily_batch(full):
    with dbmod.SessionLocal() as s:
        assert s.scalar(select(func.count()).select_from(Report)) == 19 * 3


def test_each_audience_gets_its_own_view(full):
    client, login = full
    student = client.get("/api/relatorios/aluno-lucas", headers=login("lucas@aluno.demo")).json()
    guardian = client.get("/api/relatorios/aluno-lucas", headers=login("maria@familia.demo")).json()
    teacher = client.get("/api/relatorios/aluno-lucas", headers=login("prof.ana@escola.demo")).json()
    assert [r["audience"] for r in (student, guardian, teacher)] == ["aluno", "responsavel", "professor"]
    assert student["generator"] == "llm:mock" and student["problems"] == []
    assert "EF06MA07" in teacher["text"] and "EF06MA07" not in guardian["text"] and "EF06MA07" not in student["text"]
    assert "frações" in guardian["text"]  # lacuna em linguagem simples
    assert "há 2 dias" in guardian["text"]  # tempo desde a última aula
    assert len(student["text"]) < len(guardian["text"])
    facts = guardian["facts"]
    assert {g["node_id"] for g in facts["gaps"]} & {"EF06MA07", "EF06MA10"}
    assert facts["days_since_last_activity"] == 2


def test_report_access_follows_roles_and_consent(full):
    client, login = full
    assert client.get("/api/relatorios/aluno-lucas", headers=login("rita@familia.demo")).status_code == 403
    assert client.get("/api/relatorios/aluno-rafa", headers=login("prof.ana@escola.demo")).status_code == 403
    assert client.get("/api/relatorios/aluno-lucas", headers=login("revisor@equipe.demo")).status_code == 403
    assert client.get("/api/relatorios/aluno-pedro", headers=login("joao@familia.demo")).status_code == 403  # sem consentimento


def test_new_student_without_data_gets_no_analysis(full):
    with dbmod.SessionLocal() as s:
        report = redator.write_report(s, "aluno-bia", Audience.RESPONSAVEL)
        assert report.generator == "template"
        assert "pouco tempo" in report.text


class LyingProvider:
    name = "mentiroso"

    def write_report(self, facts, audience, reference):
        return f"{facts['student_name']} acertou 99% de tudo e está atrasado em Números."


class DownProvider:
    name = "fora-do-ar"

    def write_report(self, facts, audience, reference):
        raise LLMUnavailable("sem conexão")


def test_invented_facts_fall_back_to_the_factual_template(full):
    llm.set_provider(LyingProvider())
    try:
        with dbmod.SessionLocal() as s:
            report = redator.write_report(s, "aluno-lucas", Audience.RESPONSAVEL)
            assert report.generator == "template:fallback"
            assert any("99" in p for p in report.problems)
            assert any("alarmante" in p for p in report.problems)
            assert "99%" not in report.text
    finally:
        llm.set_provider(None)


def test_llm_outage_uses_template(full):
    llm.set_provider(DownProvider())
    try:
        with dbmod.SessionLocal() as s:
            report = redator.write_report(s, "aluno-lucas", Audience.ALUNO)
            assert report.generator == "template" and "LLM indisponível" in report.problems[0]
    finally:
        llm.set_provider(None)


def test_regenerate_and_batch_are_idempotent_per_day(full):
    client, login = full
    maria = login("maria@familia.demo")
    first = client.post("/api/relatorios/aluno-lucas/gerar", headers=maria).json()
    second = client.post("/api/relatorios/aluno-lucas/gerar", headers=maria).json()
    assert first["id"] == second["id"]  # um relatório por aluno, público e dia
    with dbmod.SessionLocal() as s:
        before = s.scalar(select(func.count()).select_from(Report))
        out = redator.run_daily(s)
        assert out["reports"] == 57 and out["factual_fallbacks"] == 0
        assert s.scalar(select(func.count()).select_from(Report)) == before


def test_pdf_exports_are_audited(full):
    client, login = full
    res = client.get("/api/relatorios/aluno-lucas/pdf", headers=login("maria@familia.demo"))
    assert res.status_code == 200
    assert res.headers["content-type"] == "application/pdf"
    assert res.content.startswith(b"%PDF")
    turma = client.get("/api/professor/turmas/turma-7b/relatorio.pdf", headers=login("prof.ana@escola.demo"))
    assert turma.content.startswith(b"%PDF")
    assert 'filename="turma-7o-B.pdf"' in turma.headers["content-disposition"]
    with dbmod.SessionLocal() as s:
        actions = {a.action for a in s.scalars(select(AuditLog)).all()}
    assert {"exportou_pdf_relatorio", "exportou_pdf_turma"} <= actions


def test_batch_endpoint_for_team(full):
    client, login = full
    assert client.post("/api/relatorios/lote", headers=login("revisor@equipe.demo")).json()["reports"] == 57
    assert client.post("/api/relatorios/lote", headers=login("prof.ana@escola.demo")).status_code == 403
