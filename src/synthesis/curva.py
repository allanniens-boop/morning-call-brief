"""Guarda o histórico da curva e calcula quanto ela subiu ou caiu."""
import json
import re
from pathlib import Path

LINE = re.compile(r"(\d+) d\.u\.: pre ([\d.]+)% \| real ([\d.]+)%")


def variation(doc, path: Path) -> str:
    history = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    day = doc.published_at.date().isoformat()
    history[day] = doc.tables_summary
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(history), encoding="utf-8")

    older = [d for d in history if d < day]
    if not older:
        return "Variação: ainda não há curva anterior salva."
    before = {v: (float(p), float(r)) for v, p, r in LINE.findall(history[max(older)])}
    lines = [f"Variação desde {max(older)} (em pontos-base; 100 = 1 ponto percentual):"]
    for vertex, pre, real in LINE.findall(doc.tables_summary):
        if vertex in before:
            old_pre, old_real = before[vertex]
            lines.append(f"{vertex} d.u.: pre {(float(pre) - old_pre) * 100:+.0f} | "
                         f"real {(float(real) - old_real) * 100:+.0f}")
    return "\n".join(lines)
