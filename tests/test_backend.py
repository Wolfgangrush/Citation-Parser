from io import BytesIO
from pathlib import Path

import backend


def test_scc_reporter_regex_matches_standard_order():
    sample = "Reported in (2024) 10 SCC 456 on bail jurisprudence."
    detected = backend.detect_scc_reporter_citation(sample)
    assert detected is not None
    assert detected["year"] == 2024
    assert detected["scc_citation"] == "(2024) 10 SCC 456"
    assert detected["detected_format"] == "scc_reporter"
    assert backend.detect_citation_format(sample) == "scc_reporter"


def test_scc_reporter_alternate_volume_year_page():
    detected = backend.detect_scc_reporter_citation("Cited as SCC 10 (2024) 456.")
    assert detected is not None
    assert detected["year"] == 2024
    assert detected["scc_citation"] == "(2024) 10 SCC 456"


def test_manupatra_court_codes_distinguish_de_and_ph():
    de_hit = backend.detect_manupatra_citation("Citation: Manu/DE/2024/456")
    ph_hit = backend.detect_manupatra_citation("Citation: Manu/PH/2024/789")
    assert de_hit is not None and de_hit["court_code"] == "DE"
    assert ph_hit is not None and ph_hit["court_code"] == "PH"

    rules = backend.format_specific_rules("manupatra")
    assert "DE/DEL (Delhi)" in rules
    assert "PH (Punjab & Haryana)" in rules
    assert "PH/DB (Delhi)" not in rules


def test_bsa_adhiniyam_and_acts_referred_extraction():
    structured = (
        "Acts Referred:\n"
        "- Bharatiya Sakshya Adhiniyam, 2023\n"
        "- BNSS\n"
        "JUDGMENT\n"
        "Heard."
    )
    acts = backend.extract_acts_referred(structured)
    assert "Bharatiya Sakshya Adhiniyam, 2023" in acts
    assert "BNSS" in acts

    fallback = backend.extract_acts_referred(
        "The prosecution relied on Section 45 of the Bharatiya Sakshya Adhiniyam, 2023."
    )
    assert any("Bharatiya Sakshya Adhiniyam" in item for item in fallback)


def test_is_section_reference_accepts_section_symbol_for_any_act():
    assert backend.is_section_reference("Negotiable Instruments Act §138") is True
    assert backend.is_section_reference("Limitation Act §5") is True
    refs = backend.section_references(
        ["Negotiable Instruments Act §138", "Limitation Act §5", "IPC 302"]
    )
    assert "Negotiable Instruments Act §138" in refs
    assert "Limitation Act §5" in refs
    assert "IPC §302" in refs


def test_extract_directions_generic_and_court_priority():
    text = (
        "IN THE SUPREME COURT OF INDIA\n"
        "CRIMINAL APPELLATE JURISDICTION\n"
        "While reversing the order of IN THE HIGH COURT OF JUDICATURE AT BOMBAY,\n"
        "the impugned order dated 01-01-2024 is set aside.\n"
        "The appeal stands allowed accordingly.\n"
        "Pending application(s), if any, shall stand disposed of."
    )
    court, _ = backend.extract_court_and_bench(text)
    assert court == "Supreme Court of India"

    directions = backend.extract_directions(text)
    assert len(directions) >= 2
    assert all("Chande" not in d for d in directions)


def test_extract_universal_outcome_prefers_final_disposition():
    text = (
        "The High Court set aside the order of the trial court and allowed the writ petition. "
        "Aggrieved by the said order, the appellant approached this Court.\n"
        + ("Discussion of facts. " * 20)
        + "\nFor the foregoing reasons, the appeal is dismissed."
    )
    outcome = backend.extract_universal_outcome(text)
    assert outcome["disposition"] == "Appeal is dismissed"


def test_parse_citation_invokes_ai_by_default_for_scc_and_respects_flags(monkeypatch):
    calls = []

    def fake_ollama(pdf_text, filename):
        calls.append(filename)
        return {
            "citation_name": "Alpha v. Beta",
            "court": "Supreme Court of India",
            "year": 2024,
            "petition_type": "APEAL",
            "holding": "Test holding.",
            "ratio": "Test ratio.",
        }

    monkeypatch.setattr(backend, "AI_PROVIDER", "ollama")
    monkeypatch.setattr(backend, "parse_with_ollama", fake_ollama)
    monkeypatch.delenv("FAST_PARSE_FORMATS", raising=False)
    monkeypatch.delenv("FORCE_AI_PARSE", raising=False)

    result = backend.parse_citation(
        "Reported in (2024) 10 SCC 456. Alpha v. Beta.",
        "alpha.pdf",
    )
    assert calls == ["alpha.pdf"]
    assert result["scc_citation"] == "(2024) 10 SCC 456"

    # HIGH_COURT_ORDER_USE_AI=false skips AI for high_court_order
    calls.clear()
    monkeypatch.setenv("HIGH_COURT_ORDER_USE_AI", "false")
    hc_text = (
        "IN THE HIGH COURT OF JUDICATURE AT BOMBAY\n"
        "CORAM: A. B. JUDGE\n"
        "DATE: 15-03-2024\n"
        "Writ Petition No. 100 of 2024\n"
        "The petition is disposed of."
    )
    backend.parse_citation(hc_text, "hc.pdf")
    assert calls == []

    # FORCE_AI_PARSE=true forces AI even when HIGH_COURT_ORDER_USE_AI=false
    monkeypatch.setenv("FORCE_AI_PARSE", "true")
    backend.parse_citation(hc_text, "hc.pdf")
    assert calls == ["hc.pdf"]


def test_fallback_from_hints_preserves_citations_laws_and_quotes():
    hints = backend.extract_format_hints(
        "Reported at (2024) 10 SCC 456 and Manu/DE/2024/100 and "
        "https://indiankanoon.org/doc/999999/ .\n"
        'The Court observed that "bail is the rule and jail is the exception in criminal jurisprudence".\n'
        "Section 439 CrPC applies."
    )
    hints["pdf_text"] = (
        'The Court observed that "bail is the rule and jail is the exception in criminal jurisprudence".\n'
        "Section 439 CrPC applies."
    )
    hints["scc_citation"] = "(2024) 10 SCC 456"
    hints["manupatra_citation"] = "Manu/DE/2024/100"
    hints["indian_kanoon_url"] = "https://indiankanoon.org/doc/999999/"

    parsed = backend.fallback_from_hints(hints, "sample.pdf")
    assert parsed["scc_citation"] == "(2024) 10 SCC 456"
    assert parsed["manupatra_citation"] == "Manu/DE/2024/100"
    assert parsed["indian_kanoon_url"] == "https://indiankanoon.org/doc/999999/"
    assert any("Code of Criminal Procedure" in law for law in parsed["laws"])
    assert len(parsed["key_quotes"]) >= 1


def test_codex_cli_uses_stdin_and_gemini_uses_header(monkeypatch):
    captured_subprocess = {}

    def fake_run(cmd, **kwargs):
        captured_subprocess["cmd"] = cmd
        captured_subprocess["kwargs"] = kwargs

        class Proc:
            returncode = 0
            stdout = '{"citation_name": "A v. B"}'
            stderr = ""

        return Proc()

    monkeypatch.setattr(backend.subprocess, "run", fake_run)
    res = backend.parse_with_codex_cli("Judgment text", "case.pdf")
    assert res["citation_name"] == "A v. B"
    assert captured_subprocess["cmd"][-1] == "-"
    assert "Judgment text" in captured_subprocess["kwargs"]["input"]
    assert "untrusted" in captured_subprocess["kwargs"]["input"].lower()

    captured_req = {}

    def fake_post(url, **kwargs):
        captured_req["url"] = url
        captured_req["kwargs"] = kwargs

        class Resp:
            ok = True
            status_code = 200

            def json(self):
                return {"candidates": [{"content": {"parts": [{"text": '{"citation_name": "G v. H"}'}]}}]}

        return Resp()

    monkeypatch.setenv("GEMINI_API_KEY", "secret-gemini-key")
    monkeypatch.setattr(backend.requests, "post", fake_post)
    gres = backend.parse_with_gemini("Judgment text", "case.pdf")
    assert gres["citation_name"] == "G v. H"
    assert "params" not in captured_req["kwargs"]
    assert captured_req["kwargs"]["headers"]["x-goog-api-key"] == "secret-gemini-key"


def test_api_auth_cors_origin_csrf_and_crud(client, auth_headers, monkeypatch):
    # Unauthenticated API requests fail closed
    assert client.get("/api/citations").status_code == 401
    assert client.get("/api/stats").status_code == 401
    assert client.delete("/api/delete/1").status_code == 401
    assert client.post("/api/export/google").status_code == 401

    # Public health endpoint succeeds
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.get_json() == {"status": "ok"}

    # CORS restricts origins (never wildcard)
    bad_cors = client.get("/api/citations", headers={"Origin": "https://evil.example", **auth_headers})
    assert bad_cors.headers.get("Access-Control-Allow-Origin") != "*"
    assert bad_cors.headers.get("Access-Control-Allow-Origin") != "https://evil.example"

    good_cors = client.get("/api/citations", headers={"Origin": "http://localhost:5757", **auth_headers})
    assert good_cors.headers.get("Access-Control-Allow-Origin") == "http://localhost:5757"

    # Disallowed Origin on mutating request returns 403
    evil_delete = client.delete(
        "/api/delete/1",
        headers={"Origin": "https://evil.example", **auth_headers},
    )
    assert evil_delete.status_code == 403

    # Upload PDF -> Create -> Read -> Filter -> Update -> Delete
    monkeypatch.setattr(backend, "extract_pdf_text", lambda _path: "A" * 250)
    monkeypatch.setattr(
        backend,
        "parse_citation",
        lambda _text, _name: {
            "citation_name": "State of Maharashtra v. Rao",
            "court": "Supreme Court of India",
            "year": 2024,
            "petition_type": "APEAL - Criminal Appeal",
            "case_number": "Criminal Appeal No. 12 of 2024",
            "detected_format": "supreme_court_order",
            "disposition": "Appeal allowed",
            "date_judgment": "15-03-2024",
            "sections": ["IPC §302", "CrPC §439"],
            "judges": ["Justice One"],
            "holding": "Conviction set aside.",
            "ratio": "Benefit of doubt.",
        },
    )

    upload_resp = client.post(
        "/api/upload",
        data={"pdf": (BytesIO(b"%PDF-1.4 dummy"), "rao.pdf"), "filename": "rao.pdf"},
        content_type="multipart/form-data",
        headers=auth_headers,
    )
    assert upload_resp.status_code == 201
    created = upload_resp.get_json()
    cid = created["id"]

    # Near-duplicate detection with matching citation_name and date_judgment
    with backend.app.app_context():
        dup = backend.find_near_duplicate(
            {"citation_name": "State of Maharashtra v. Rao", "date_judgment": "15.03.2024", "court": "Other"},
            "different_file.pdf",
        )
        assert dup is not None and dup.id == cid

    # Section filter supports "IPC 302" and "Section 439"
    assert len(client.get("/api/citations?section=IPC+302", headers=auth_headers).get_json()) == 1
    assert len(client.get("/api/citations?section=Section+439", headers=auth_headers).get_json()) == 1

    # Court and Disposition filters work
    assert len(client.get("/api/citations?court=Supreme+Court", headers=auth_headers).get_json()) == 1
    assert len(client.get("/api/citations?court=Bombay", headers=auth_headers).get_json()) == 0
    assert len(client.get("/api/citations?disposition=Allowed", headers=auth_headers).get_json()) == 1
    assert len(client.get("/api/citations?disposition=Dismissed", headers=auth_headers).get_json()) == 0

    # Update works
    put_resp = client.put(
        f"/api/citations/{cid}",
        json={"notes": "Reviewed"},
        headers=auth_headers,
    )
    assert put_resp.status_code == 200
    assert put_resp.get_json()["notes"] == "Reviewed"

    # Session login + CSRF enforcement + dashboard rendering
    anon_home = client.get("/")
    assert anon_home.status_code == 200
    assert b"Unlock Dashboard" in anon_home.data
    assert b"State of Maharashtra v. Rao" not in anon_home.data

    login_resp = client.post("/login", json={"token": "test-api-token"})
    assert login_resp.status_code == 200
    csrf_token = login_resp.get_json()["csrf_token"]

    auth_home = client.get("/")
    html = auth_home.data.decode("utf-8")
    assert "IPC §302" in html
    assert "<option>supreme_court_order</option>" in html
    assert "<option>scc_reporter</option>" in html
    assert "<option>manupatra</option>" in html
    assert "<option>indian_kanoon</option>" in html

    # Session DELETE without CSRF fails; with CSRF succeeds
    no_csrf = client.delete(f"/api/delete/{cid}")
    assert no_csrf.status_code == 403
    with_csrf = client.delete(f"/api/delete/{cid}", headers={"X-CSRF-Token": csrf_token})
    assert with_csrf.status_code == 200


def test_dashboard_template_escapes_judges_in_js():
    template_path = Path(__file__).resolve().parents[1] / "templates" / "dashboard.html"
    content = template_path.read_text(encoding="utf-8")
    assert "esc((c.judges || []).slice(0, 2).join(', ') || 'N/A')" in content
