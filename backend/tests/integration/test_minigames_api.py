"""Minijogos, conquistas, limites de uso e métricas de engajamento pela API."""

import pytest
from sqlalchemy import select

from app.config import get_settings
from app.models import MinigameSession, MinigameVariant, Question


def start(api, headers, template_id, mode, node_id):
    return api.client.post("/api/minijogos/iniciar", json={"template_id": template_id, "mode": mode, "node_id": node_id},
                           headers=headers)


def perfect(db, session_id):
    session = db.get(MinigameSession, session_id)
    variant = db.get(MinigameVariant, session.variant_id)
    p = variant.params
    if variant.template_id == "balanca":
        return {"attempts": [p["x"]]}
    if variant.template_id == "chuva_respostas":
        return {"tapped": [i["id"] for i in p["items"] if i["correct"]]}
    if variant.template_id == "pares_memoria":
        return {"matched": sorted({c["pair"] for c in session.public["cards"]}), "flips": 2 * len(p["pairs"])}
    raise AssertionError(variant.template_id)


def test_catalog_only_opens_games_of_unlocked_skills(api):
    bia = api.login("bia@aluno.demo")
    games = api.client.get("/api/minijogos", headers=bia).json()
    assert len(games) == 13
    by_node = {g["node_id"]: g["available"] for g in games}
    assert by_node["EF06MA01"] is True  # raiz: liberada
    assert by_node["EF07MA18"] is False  # equações: bloqueada
    locked = start(api, bia, "balanca", "equacao", "EF07MA18")
    assert locked.status_code == 422


def test_full_game_flow_with_reduced_weight_and_final_challenge(api, db_session):
    bia = api.login("bia@aluno.demo")
    res = start(api, bia, "chuva_respostas", "verbos", "EF06LP04")
    assert res.status_code == 200, res.text
    game = res.json()
    assert game["label"] == "Aprovado"  # pacote inicial aprovado
    assert all("correct" not in it for it in game["public"]["items"])

    done = api.client.post(f"/api/minijogos/{game['session_id']}/finalizar",
                           json={"submission": perfect(db_session, game["session_id"])}, headers=bia).json()
    assert done["score"] == 1.0
    game_gain = done["update"]["after"] - done["update"]["before"]
    assert done["xp_gained"] == 20
    assert {b["id"] for b in done["new_badges"]} >= {"jogador"}

    q = db_session.get(Question, done["challenge"]["id"])
    assert "answer" not in done["challenge"]
    ch = api.client.post(f"/api/minijogos/{game['session_id']}/desafio", json={"response": q.answer}, headers=bia).json()
    assert ch["correct"] is True
    challenge_gain = next(u for u in ch["updates"] if u["node_id"] == "EF06LP04")
    # o placar do jogo conta bem menos que uma questão embutida
    assert game_gain < (challenge_gain["after"] - challenge_gain["before"])
    again = api.client.post(f"/api/minijogos/{game['session_id']}/desafio", json={"response": q.answer}, headers=bia)
    assert again.status_code == 422


def test_variants_are_reused_across_students_and_new_ones_generated_on_demand(api, db_session):
    bia, rafa = api.login("bia@aluno.demo"), api.login("rafa@aluno.demo")
    first = start(api, bia, "balanca", "variavel", "EF07MA13")
    assert first.status_code == 422  # EF07MA13 bloqueada para a Bia (depende de EF06MA01 e EF06MA03)

    ids_bia = []
    for _ in range(3):
        g = start(api, bia, "reta_numerica", "decimais", "EF06MA01").json()
        ids_bia.append(db_session.get(MinigameSession, g["session_id"]).variant_id)
        db_session.expire_all()
    assert len(set(ids_bia)) == 3  # a mesma aluna não repete variação
    generated = db_session.get(MinigameVariant, ids_bia[-1])
    assert generated.trust == "gerado_nao_validado" and generated.generated_by == "codigo"
    g_rafa = start(api, rafa, "reta_numerica", "decimais", "EF06MA01").json()
    assert db_session.get(MinigameSession, g_rafa["session_id"]).variant_id == ids_bia[0]  # reaproveitada


def test_secret_word_guesses_are_checked_by_the_server(api, db_session):
    bia = api.login("bia@aluno.demo")
    game = start(api, bia, "palavra_secreta", "ortografia", "EF67LP32")
    assert game.status_code == 200, game.text
    game = game.json()
    assert "word" not in game["public"]
    sid = game["session_id"]
    word = db_session.get(MinigameVariant, db_session.get(MinigameSession, sid).variant_id).params["word"]
    bad = api.client.post(f"/api/minijogos/{sid}/palpite", json={"guess": "x"}, headers=bia)
    assert bad.status_code == 422
    ok = api.client.post(f"/api/minijogos/{sid}/palpite", json={"guess": word}, headers=bia).json()
    assert ok["solved"] and set(ok["colors"]) == {"certo"}
    done = api.client.post(f"/api/minijogos/{sid}/finalizar", json={"submission": {}}, headers=bia).json()
    assert done["score"] == 1.0


def test_cannot_touch_someone_elses_game(api):
    bia, rafa = api.login("bia@aluno.demo"), api.login("rafa@aluno.demo")
    game = start(api, bia, "reta_numerica", "decimais", "EF06MA01").json()
    res = api.client.post(f"/api/minijogos/{game['session_id']}/finalizar", json={"submission": {}}, headers=rafa)
    assert res.status_code == 404


def test_games_need_consent(api):
    pedro = api.login("pedro@aluno.demo")
    assert api.client.get("/api/minijogos", headers=pedro).status_code == 403


def test_achievements_streak_and_avatars(api):
    bia = api.login("bia@aluno.demo")
    ach = api.client.get("/api/alunos/aluno-bia/conquistas", headers=bia).json()
    assert ach["streak"] == 0 and not any(b["earned"] for b in ach["badges"])
    assert ach["avatar"] == "classico-p"
    skins = {s["id"]: s for s in ach["skins"]}
    assert skins["classico"]["unlocked"] and not skins["astronauta"]["unlocked"]
    assert skins["astronauta"]["missing"] == skins["astronauta"]["chispas"] - ach["xp"]
    locked = api.client.put("/api/alunos/eu/avatar", json={"avatar": "astronauta-f"}, headers=bia)
    assert locked.status_code == 422
    assert "Chispas" in locked.json()["detail"]["message"]
    for external in ("🦉", "https://exemplo.com/eu.jpg", "data:image/png;base64,AAAA"):
        res = api.client.put("/api/alunos/eu/avatar", json={"avatar": external}, headers=bia)
        assert res.status_code == 422 and "não é possível enviar fotos" in res.json()["detail"]["message"]
    res = api.client.post("/api/estudo/responder", json={"question_id": "EF06MA01-q1", "response": "0,5"}, headers=bia).json()
    assert [b["id"] for b in res["new_badges"]] == ["primeiro_passo"]
    assert res["streak"] == 1
    ach = api.client.get("/api/alunos/aluno-bia/conquistas", headers=bia).json()
    assert ach["streak"] == 1
    ok = api.client.put("/api/alunos/eu/avatar", json={"avatar": "classico-f"}, headers=bia)
    assert ok.status_code == 200 and ok.json()["avatar"] == "classico-f"
    # responsável também vê as conquistas
    assert api.client.get("/api/alunos/aluno-bia/conquistas", headers=api.login("maria@familia.demo")).status_code == 200


@pytest.fixture
def daily_cap():
    settings = get_settings()
    settings.daily_minutes_cap = 1
    yield
    settings.daily_minutes_cap = 0


def test_limits_off_by_default(api):
    lim = api.client.get("/api/estudo/limites", headers=api.login("bia@aluno.demo")).json()
    assert lim["enabled"] is False and lim["cap_reached"] is False


def test_daily_cap_hook_blocks_games_and_pauses_study(api, daily_cap):
    bia = api.login("bia@aluno.demo")
    api.client.post("/api/estudo/responder", json={"question_id": "EF06MA01-q1", "response": "0,5"}, headers=bia)
    lim = api.client.get("/api/estudo/limites", headers=bia).json()
    assert lim["enabled"] and lim["cap_reached"]
    res = start(api, bia, "reta_numerica", "decimais", "EF06MA01")
    assert res.status_code == 423 and res.json()["detail"]["code"] == "limite_diario"


def test_engagement_metrics_for_teacher_and_school(api, db_session):
    lucas = api.login("lucas@aluno.demo")  # aluno do 7º B, turma da prof. Ana
    game = start(api, lucas, "chuva_respostas", "verbos", "EF06LP04").json()
    api.client.post(f"/api/minijogos/{game['session_id']}/finalizar",
                    json={"submission": perfect(db_session, game["session_id"])}, headers=lucas)
    bia = api.login("bia@aluno.demo")
    m = api.client.get("/api/metricas/engajamento", headers=api.login("prof.ana@escola.demo")).json()
    features = {f["feature"]: f for f in m["features"]}
    assert features["minijogo"]["students"] == 1
    assert m["games"][0]["template_id"] == "chuva_respostas"
    assert len(m["weekly_active"]) == 4
    assert api.client.get("/api/metricas/engajamento", headers=bia).status_code == 403
    admin = api.client.get("/api/metricas/engajamento", headers=api.login("admin@escola.demo")).json()
    assert admin["students"] >= m["students"]  # escola inteira x turmas da professora


def test_seeded_variants_are_all_playable(api, db_session):
    rows = db_session.scalars(select(MinigameVariant)).all()
    assert len(rows) == 39 and all(r.status == "jogavel" and r.trust == "aprovado" for r in rows)


def test_skins_unlock_as_chispas_grow(api, db_session):
    from app.models import StudentProfile
    profile = db_session.get(StudentProfile, "aluno-bia")
    profile.xp = 760  # passou dos 750 do Marcobô Astronauta
    db_session.commit()
    bia = api.login("bia@aluno.demo")
    res = api.client.put("/api/alunos/eu/avatar", json={"avatar": "astronauta-f"}, headers=bia)
    assert res.status_code == 200
    me = api.client.get("/api/auth/me", headers=bia).json()
    assert me["student"]["avatar"] == "astronauta-f"
