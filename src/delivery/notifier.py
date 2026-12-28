from datetime import datetime
from pathlib import Path


def save_report(text: str, now: datetime, folder: str = "data/reports") -> Path:
    path = Path(folder) / f"{now:%Y-%m-%d}.md"  # rodar de novo atualiza o do dia
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path
