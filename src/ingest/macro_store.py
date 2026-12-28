"""Guarda a última âncora válida para quando a fonte falhar."""
from datetime import datetime
from pathlib import Path

from src.schemas.document import SAO_PAULO, NormalizedDocument


def get_latest(path: Path, fetch, now: datetime):
    """Devolve (documento, status): 'novo', 'salvo' ou 'indisponivel'."""
    try:
        doc = fetch()
    except (OSError, ValueError, KeyError) as error:  # rede ou resposta ruim
        print(f"Falha na busca: {error}")
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(doc.model_dump_json(), encoding="utf-8")
        return doc, "novo"

    if path.exists():
        doc = NormalizedDocument.model_validate_json(path.read_text(encoding="utf-8"))
        if doc.valid_until and now.date() <= doc.valid_until.date():
            return doc, "salvo"
    return None, "indisponivel"


if __name__ == "__main__":
    from src.ingest.bcb_fetcher import fetch_selic, to_document

    now = datetime.now(SAO_PAULO)
    doc, status = get_latest(
        Path("data/macro_store/bcb_latest.json"),
        lambda: to_document(fetch_selic(), now),
        now,
    )
    print(status, "|", doc.published_at.date() if doc else "sem Focus")
