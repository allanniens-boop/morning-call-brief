"""Lê o CSV da ETTJ (ANBIMA). Curva de títulos públicos, não é a curva DI."""
from datetime import datetime, timedelta
from pathlib import Path

from src.schemas.document import SAO_PAULO, Citation, NormalizedDocument

VERTICES = (252, 504, 756, 1260, 2394)  # cerca de 1, 2, 3, 5 e 9,5 anos


def _number(text: str) -> float:
    return float(text.replace(".", "").replace(",", "."))


def parse_ettj(path: Path, collected_at: datetime) -> NormalizedDocument:
    # latin-1 lê qualquer byte; os números são iguais em qualquer codificação
    lines = path.read_text(encoding="latin-1").splitlines()
    if not lines:
        raise ValueError("CSV vazio")
    date = datetime.strptime(lines[0].split(";")[0], "%d/%m/%Y").replace(tzinfo=SAO_PAULO)

    rows = {}
    for line in lines:
        parts = line.split(";")
        vertex = parts[0].replace(".", "")
        if vertex.isdigit() and len(parts) >= 4 and all(parts[1:4]):
            rows[int(vertex)] = [_number(p) for p in parts[1:4]]

    missing = [v for v in VERTICES if v not in rows]
    if missing:
        raise ValueError(f"Vértices ausentes no CSV: {missing}")

    table = "\n".join(
        f"{v} d.u.: pre {rows[v][1]:.2f}% | real {rows[v][0]:.2f}% | implicita {rows[v][2]:.2f}%"
        for v in VERTICES
    )
    return NormalizedDocument(
        source_id="anbima_ettj",
        title="ANBIMA - ETTJ (titulos publicos)",
        cadence="daily",
        category="di_rates",  # categoria do spec; o título diz o que é de fato
        published_at=date,
        collected_at=collected_at,
        valid_until=date + timedelta(days=5),
        content_text="Curva de juros estimada pela ANBIMA.",
        tables_summary=table,
        citations=[Citation(locator=f"{path.name}, data {date:%d/%m/%Y}")],
    )


if __name__ == "__main__":
    doc = parse_ettj(Path("data/reports_raw/ettj.csv"), datetime.now(SAO_PAULO))
    print(doc.published_at.date())
    print(doc.tables_summary)
