"""Expectativas do Focus para a Selic, pela API Olinda do Banco Central."""
import json
from datetime import datetime, timedelta
from urllib.parse import quote, urlencode
from urllib.request import urlopen

from src.schemas.document import SAO_PAULO, Citation, NormalizedDocument

URL = "https://olinda.bcb.gov.br/olinda/servico/Expectativas/versao/v1/odata/ExpectativasMercadoSelic"


def fetch_selic() -> list[dict]:
    params = {"$top": 100, "$orderby": "Data desc",
              "$filter": "baseCalculo eq 0", "$format": "json"}
    query = urlencode(params, quote_via=quote, safe="$")
    with urlopen(f"{URL}?{query}", timeout=30) as response:
        return json.load(response)["value"]


def to_document(rows: list[dict], collected_at: datetime) -> NormalizedDocument:
    if not rows:
        raise ValueError("A API do BCB não devolveu dados")
    latest = max(r["Data"] for r in rows)
    current = [r for r in rows if r["Data"] == latest]
    # "R1/2027" -> ordena por ano e depois pelo número da reunião
    current.sort(key=lambda r: (r["Reuniao"].split("/")[1], r["Reuniao"]))
    lines = [f'{r["Reuniao"]}: mediana {r["Mediana"]:.2f}% a.a.' for r in current]
    date = datetime.fromisoformat(latest).replace(tzinfo=SAO_PAULO)
    return NormalizedDocument(
        source_id="bcb_focus_selic",
        title="Focus - expectativas para a Selic",
        cadence="weekly",
        category="bcb_report",
        published_at=date,  # data de referência da pesquisa
        collected_at=collected_at,
        valid_until=date + timedelta(days=10),
        content_text="\n".join(lines),
        citations=[Citation(locator=f"API Olinda, Data={latest}")],
    )


if __name__ == "__main__":
    doc = to_document(fetch_selic(), datetime.now(SAO_PAULO))
    print(doc.published_at.date(), "| válido até", doc.valid_until.date())
    print(doc.content_text)
