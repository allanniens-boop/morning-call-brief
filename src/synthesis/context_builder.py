"""Decide o que é novo, o que é duplicado e o que ainda vale."""
from datetime import date, datetime, time, timedelta
from pathlib import Path

from src.schemas.document import SAO_PAULO, NormalizedDocument

FLOW = ("morning_call", "geopolitics")


def window_start(now: datetime, holidays: set[date]) -> datetime:
    """Início do último dia útil antes de hoje."""
    day = now.date() - timedelta(days=1)
    while day.weekday() >= 5 or day in holidays:
        day -= timedelta(days=1)
    return datetime.combine(day, time.min, SAO_PAULO)


def load_store(path: Path) -> list[NormalizedDocument]:
    if not path.exists():
        return []
    lines = path.read_text(encoding="utf-8").splitlines()
    return [NormalizedDocument.model_validate_json(x) for x in lines if x.strip()]


def save_new(path: Path, docs: list[NormalizedDocument]) -> int:
    """Grava só versões (doc_id) ainda não vistas. Rodar duas vezes não duplica."""
    seen = {d.doc_id for d in load_store(path)}
    new = {d.doc_id: d for d in docs if d.doc_id not in seen}
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as file:
        for doc in new.values():
            file.write(doc.model_dump_json() + "\n")
    return len(new)


def recent_docs(docs, now: datetime, holidays: set[date]):
    """Notícias na janela. Havendo correção, fica só a versão mais nova."""
    latest = {}
    for doc in sorted(docs, key=lambda d: d.collected_at):
        latest[doc.doc_key] = doc
    start = window_start(now, holidays)
    found = [d for d in latest.values()
             if d.category in FLOW and start <= d.published_at <= now]
    return sorted(found, key=lambda d: d.published_at, reverse=True)


def is_valid(doc, now: datetime) -> bool:
    return doc is not None and (doc.valid_until is None or now.date() <= doc.valid_until.date())
