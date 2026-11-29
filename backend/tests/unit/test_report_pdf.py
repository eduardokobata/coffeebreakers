from app.services.report_pdf import class_report, latin1, student_report


def test_latin1_keeps_accents_and_replaces_unsupported_chars():
    assert latin1("Ação “ok” → 1/2 − 3") == 'Ação "ok" -> 1/2 - 3'
    assert latin1("🌱 planta") == "? planta"


def test_student_pdf_renders():
    facts = {
        "chapters": [
            {"chapter_id": c, "title": t, "discipline": "matematica", "mastery_pct": p, "completed": 1, "total": 3}
            for c, t, p in (("A", "Números", 60), ("B", "Álgebra", 30), ("C", "Geometria", 90))
        ],
        "gaps": [{"node_id": "EF06MA07", "title": "Comparar frações", "chapter_title": "Números",
                  "origin_node_id": "EF07MA18", "origin_title": "Equações do 1º grau"}],
        "trends": [{"chapter_id": "A", "chapter_title": "Números", "delta_pp": 12, "direction": "subiu"}],
    }
    report = {"audience": "responsavel", "day": "2026-11-29", "text": "Lucas estudou “bastante”.", "facts": facts,
              "generator_label": "Texto padrão"}
    pdf = student_report(report, "Lucas Souza", 7)
    assert pdf.startswith(b"%PDF") and len(pdf) > 1500


def test_class_pdf_renders():
    dash = {"class": {"name": "7º B", "consented": 1},
            "chapters": [{"title": "Números", "class_mastery": 0.5}],
            "gaps": [], "students": [{"name": "Lucas", "completed_nodes": 3, "remediation_nodes": 1, "days_since_last_activity": 0}]}
    assert class_report(dash, "Ana", "2026-11-29").startswith(b"%PDF")
