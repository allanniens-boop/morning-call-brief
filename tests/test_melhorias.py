from datetime import datetime

from src.schemas.document import SAO_PAULO, Citation, NormalizedDocument
from src.synthesis import gemini
from src.synthesis.curva import variation
from src.synthesis.filtros import relevant


def doc(title, table="", day=23, category="morning_call"):
    when = datetime(2026, 12, day, tzinfo=SAO_PAULO)
    return NormalizedDocument(
        source_id="s", title=title, cadence="daily", category=category,
        published_at=when, collected_at=when, content_text=title,
        tables_summary=table, citations=[Citation(locator="http://x")])


def test_filtro_tira_ruido():
    rules = {"macro": ["selic"], "geopolitica": ["guerra"], "ignorar": ["bolsa família"]}
    docs = [doc("Selic cai"), doc("Bolsa Família e Selic"), doc("Receita de bolo"),
            doc("Guerra avança", category="geopolitics")]
    assert [d.title for d in relevant(docs, {}, rules)] == ["Selic cai", "Guerra avança"]


def test_variacao_da_curva(tmp_path):
    path = tmp_path / "h.json"
    variation(doc("a", "252 d.u.: pre 13.00% | real 5.00%", 23), path)
    text = variation(doc("a", "252 d.u.: pre 13.25% | real 4.90%", 24), path)
    assert "pre +25 | real -10" in text


def test_usa_modelo_reserva(monkeypatch):
    def fake(model, *args):
        if model == "ocupado":
            raise gemini.Ocupado("503")
        return model
    monkeypatch.setenv("GEMINI_MODEL", "ocupado")
    monkeypatch.setattr(gemini, "_call", fake)
    monkeypatch.setattr(gemini.time, "sleep", lambda s: None)
    assert gemini.ask("oi") == "gemini-flash-lite-latest"
