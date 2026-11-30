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
    assert roles == {"aluno", "responsavel", "professor", "admin_escola"}  # o revisor foi incorporado ao professor


def test_demo_accounts_keep_every_seeded_profile_and_expose_tags(api):
    accounts = {a["email"]: a for a in api.client.get("/api/auth/contas-demo").json()}
    assert len(accounts) == 9
    assert all(a["note"] and a["tags"] and a["role_label"] for a in accounts.values())
    assert all("password" not in a for a in accounts.values())  # a senha nunca vai para o navegador
    labels = lambda email: {t["label"] for t in accounts[email]["tags"]}  # noqa: E731
    assert {"7º ano", "Turma 7º B", "Revisão aberta"} <= labels("lucas@aluno.demo")
    assert "Revisa conteúdos" in labels("prof.ana@escola.demo")
    assert "Conta nova" in labels("bia@aluno.demo")
    assert "Aguardando autorização" in labels("pedro@aluno.demo")
    assert "Autorização pendente" in labels("joao@familia.demo")
    assert accounts["admin@escola.demo"]["role_label"] == "Equipe"
    assert all(t["tone"] in {"neutral", "primary", "accent"} for a in accounts.values() for t in a["tags"])


def test_quick_login_opens_a_session_only_for_seeded_test_accounts(api):
    res = api.client.post("/api/auth/acesso-rapido", json={"email": "Prof.Ana@escola.demo"})
    assert res.status_code == 200, res.text
    me = api.client.get("/api/auth/me", headers={"Authorization": f"Bearer {res.json()['token']}"}).json()
    assert me["user"]["role"] == "professor"
    _signup(api)  # conta comum: não entra pelo acesso rápido
    assert api.client.post("/api/auth/acesso-rapido", json={"email": "clara@exemplo.com"}).status_code == 404


def test_quick_login_can_be_turned_off(api):
    from app.config import get_settings
    settings = get_settings()
    settings.quick_login_enabled = False
    try:
        assert api.client.get("/api/auth/contas-demo").json() == []
        assert api.client.post("/api/auth/acesso-rapido", json={"email": "prof.ana@escola.demo"}).status_code == 404
    finally:
        settings.quick_login_enabled = True


def test_login_checks_the_selected_role_only_after_the_password(api):
    ok = api.client.post("/api/auth/login", json={"email": "prof.ana@escola.demo", "password": "demo123", "role": "professor"})
    assert ok.status_code == 200
    wrong = api.client.post("/api/auth/login", json={"email": "prof.ana@escola.demo", "password": "demo123", "role": "aluno"})
    assert wrong.status_code == 409
    assert wrong.json()["detail"] == {"code": "cargo_diferente",
                                      "message": "Esta conta é de Professor. Escolha Professor para entrar."}
    bad = api.client.post("/api/auth/login", json={"email": "prof.ana@escola.demo", "password": "x", "role": "aluno"})
    assert bad.json()["detail"]["code"] == "credenciais_invalidas"  # sem senha, não revela o cargo


def _signup(api, **overrides):
    body = {"name": "Clara Nunes", "email": "Clara@Exemplo.com ", "password": "segura123", "birth_date": "1988-04-12",
            **overrides}
    return api.client.post("/api/auth/cadastro", json=body)


def test_signup_creates_a_guardian_session_and_allows_login(api):
    res = _signup(api)
    assert res.status_code == 201, res.text
    data = res.json()
    assert data["user"]["role"] == "responsavel"
    assert data["user"]["email"] == "clara@exemplo.com"
    me = api.client.get("/api/auth/me", headers={"Authorization": f"Bearer {data['token']}"}).json()
    assert me["children"] == []
    api.login("clara@exemplo.com", "segura123")


def test_student_signs_up_linked_to_a_guardian_without_consent_or_class(api):
    res = _signup(api, role="aluno", name="Tiago Nunes", email="tiago@exemplo.com", grade=4,
                  guardian_email="MARIA@familia.demo", birth_date="2017-03-02")
    assert res.status_code == 201, res.text
    me = api.client.get("/api/auth/me", headers={"Authorization": f"Bearer {res.json()['token']}"}).json()
    assert me["student"]["guardian_name"] == "Maria Souza"
    assert me["student"]["grade"] == 4
    assert me["student"]["consent"] is False
    assert me["user"]["school_id"] is None  # a escola é quem aloca
    assert me["user"]["birth_date"] == "2017-03-02"
    maria = api.client.get("/api/responsavel/filhos", headers=api.login("maria@familia.demo")).json()
    assert "Tiago Nunes" in {c["name"] for c in maria}


def test_student_signup_requires_an_existing_guardian(api):
    cases = [({}, "responsavel_invalido"), ({"guardian_email": "ninguem@exemplo.com"}, "responsavel_nao_encontrado"),
             ({"guardian_email": "prof.ana@escola.demo"}, "responsavel_nao_encontrado"),
             ({"guardian_email": "maria@familia.demo", "grade": 12}, "ano_invalido")]
    for overrides, code in cases:
        res = _signup(api, **{"role": "aluno", "email": "tiago@exemplo.com", "grade": 5, **overrides})
        assert res.status_code == 422, res.text
        assert res.json()["detail"]["code"] == code


def test_signup_requires_a_valid_birth_date(api):
    cases = [({"birth_date": None}, "nascimento_invalido"), ({"birth_date": ""}, "nascimento_invalido"),
             ({"birth_date": "12/04/1988"}, "nascimento_invalido"), ({"birth_date": "2999-01-01"}, "nascimento_invalido"),
             ({"birth_date": "1880-01-01"}, "nascimento_invalido")]
    for overrides, code in cases:
        res = _signup(api, **overrides)
        assert res.status_code == 422, (overrides, res.text)
        assert res.json()["detail"]["code"] == code


def test_guardian_must_be_an_adult(api):
    from datetime import date

    today = date.today()
    almost = date(today.year - 18, today.month, today.day).toordinal() + 1  # faz 18 amanhã
    res = _signup(api, birth_date=date.fromordinal(almost).isoformat())
    assert res.status_code == 422
    assert res.json()["detail"]["code"] == "menor_de_idade"
    assert "18 anos" in res.json()["detail"]["message"]
    # no dia do aniversário de 18 anos já pode
    adult = date.fromordinal(almost - 1).isoformat()
    assert _signup(api, birth_date=adult).status_code == 201
    # o aluno pode ser menor de idade
    kid = _signup(api, role="aluno", email="kid@exemplo.com", grade=6, guardian_email="maria@familia.demo",
                  birth_date=f"{today.year - 11}-05-10")
    assert kid.status_code == 201, kid.text


def test_open_signup_does_not_create_teacher_or_school_staff(api):
    for role in ("professor", "admin_escola", "revisor"):
        assert _signup(api, role=role).status_code == 422


def test_signup_rejects_invalid_input_with_friendly_codes(api):
    cases = [({"name": "A"}, "nome_invalido"), ({"email": "sem-arroba"}, "email_invalido"),
             ({"password": "curta1"}, "senha_fraca"), ({"password": "somenteletras"}, "senha_fraca")]
    for overrides, code in cases:
        res = _signup(api, **overrides)
        assert res.status_code == 422
        assert res.json()["detail"]["code"] == code
        assert res.json()["detail"]["message"]


def test_signup_conflicts_with_existing_email_without_changing_it(api):
    res = _signup(api, email="maria@familia.demo")
    assert res.status_code == 409
    assert res.json()["detail"]["code"] == "email_em_uso"
    api.login("maria@familia.demo")  # a conta mockada continua intacta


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
    cov = api.client.get("/api/grafo/cobertura", headers=api.login("prof.ana@escola.demo")).json()
    assert cov["launchable"] == cov["total"] == 41
