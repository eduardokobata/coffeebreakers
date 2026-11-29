def test_login_and_me(api):
    headers = api.login("lucas@aluno.demo")
    me = api.client.get("/api/auth/me", headers=headers).json()
    assert me["user"]["role"] == "aluno"
    assert me["student"]["grade"] == 7
    assert me["student"]["consent"] is True
    assert me["student"]["guardian_name"] == "Maria Souza"


def test_guardian_me_lists_children(api):
    me = api.client.get("/api/auth/me", headers=api.login("maria@familia.demo")).json()
    assert {c["name"] for c in me["children"]} == {"Lucas Souza", "Beatriz Souza"}


def test_wrong_password_and_missing_token(api):
    res = api.client.post("/api/auth/login", json={"email": "lucas@aluno.demo", "password": "x"})
    assert res.status_code == 401
    assert res.json()["detail"]["code"] == "credenciais_invalidas"
    assert api.client.get("/api/auth/me").status_code == 401


def test_demo_accounts_cover_every_role(api):
    roles = {a["role"] for a in api.client.get("/api/auth/contas-demo").json()}
    assert roles == {"aluno", "responsavel", "professor", "admin_escola", "revisor"}


def test_logout_invalidates_token(api):
    headers = api.login("lucas@aluno.demo")
    api.client.post("/api/auth/logout", headers=headers)
    assert api.client.get("/api/auth/me", headers=headers).status_code == 401


def test_disciplines_and_trees(api):
    headers = api.login("lucas@aluno.demo")
    discs = {d["id"]: d for d in api.client.get("/api/grafo/disciplinas", headers=headers).json()}
    assert discs["matematica"]["chapters"] == [
        "Números", "Álgebra", "Geometria", "Grandezas e Medidas", "Probabilidade e Estatística",
    ]
    assert discs["lingua_portuguesa"]["chapters"][0] == "Leitura"

    tree = api.client.get("/api/grafo/matematica/arvore", headers=headers).json()
    algebra = next(c for c in tree if c["title"] == "Álgebra")
    eq = next(s for s in algebra["sections"] if s["title"] == "Equações")
    node = next(n for n in eq["nodes"] if n["id"] == "EF07MA18")
    prereqs = {p["id"]: p for p in node["prerequisites"]}
    assert prereqs["EF06MA10"]["cross_chapter"] is True
    assert prereqs["EF07MA13"]["cross_chapter"] is False


def test_lp_tree_marks_mapping_to_validate(api):
    headers = api.login("lucas@aluno.demo")
    tree = api.client.get("/api/grafo/lingua_portuguesa/arvore", headers=headers).json()
    statuses = {n["mapping_status"] for ch in tree for s in ch["sections"] for n in s["nodes"]}
    assert statuses == {"a_validar"}


def test_unknown_node_and_discipline_404(api):
    headers = api.login("lucas@aluno.demo")
    assert api.client.get("/api/grafo/nos/EF99XX99", headers=headers).status_code == 404
    assert api.client.get("/api/grafo/historia/arvore", headers=headers).status_code == 404


def test_every_seeded_node_meets_coverage_rule(api):
    cov = api.client.get("/api/grafo/cobertura", headers=api.login("revisor@equipe.demo")).json()
    assert cov["launchable"] == cov["total"] == 41
