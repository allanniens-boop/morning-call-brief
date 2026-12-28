from datetime import date, datetime

from src.ingest.feeds import parse_feed
from src.portfolio.loader import load_portfolio
from src.schemas.document import SAO_PAULO, NormalizedDocument
from src.synthesis.context_builder import recent_docs, save_new, window_start
from src.synthesis.report_builder import build_report

AGORA = datetime(2026, 12, 28, 7, tzinfo=SAO_PAULO)  # segunda-feira
FERIADOS = {date(2026, 12, 24), date(2026, 12, 25)}


def noticia(texto, hora=8):
    return NormalizedDocument(
        source_id="s", title="Petróleo sobe", cadence="daily", category="morning_call",
        published_at=datetime(2026, 12, 27, 10, tzinfo=SAO_PAULO),
        collected_at=datetime(2026, 12, 27, hora, tzinfo=SAO_PAULO), content_text=texto)


def test_janela_pula_fim_de_semana_e_feriado():
    assert window_start(AGORA, FERIADOS).date() == date(2026, 12, 23)


def test_nao_duplica_e_fica_com_a_correcao(tmp_path):
    antiga, nova = noticia("brent 70", 8), noticia("brent 72", 11)
    arquivo = tmp_path / "d.jsonl"
    assert save_new(arquivo, [antiga, nova]) == 2
    assert save_new(arquivo, [antiga, nova]) == 0
    assert [d.content_text for d in recent_docs([nova, antiga], AGORA, FERIADOS)] == ["brent 72"]


def test_le_rss():
    xml = (b"<rss><channel><item><title>A</title><link>http://x</link>"
           b"<pubDate>Thu, 24 Dec 2026 10:00:00 +0000</pubDate></item></channel></rss>")
    assert parse_feed(xml)[0]["published"].hour == 10


def test_relatorio_sem_ia_e_citacao_inventada():
    carteira = load_portfolio("data/portfolio.example.json")
    chaves = {"energia": ["petróleo"]}
    texto = build_report([], [noticia("brent")], carteira, chaves, [], AGORA)
    assert "| Acao petroleo | 15% | energia | não avaliada | [1] |" in texto
    falso = lambda prompt, as_json: '{"resumo": "alta [9]"}'
    texto = build_report([], [noticia("brent")], carteira, chaves, [], AGORA, ask=falso)
    assert "fontes inexistentes: [9]" in texto
