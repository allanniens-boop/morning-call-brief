"""Lê, valida e agrega a carteira."""
from collections import defaultdict
from pathlib import Path

from pydantic import BaseModel, Field, model_validator


class Position(BaseModel):
    asset: str
    weight: float = Field(gt=0, le=100)  # em %
    asset_class: str
    sector: str
    region: str


class Portfolio(BaseModel):
    positions: list[Position]

    @model_validator(mode="after")
    def check_total(self):
        total = sum(p.weight for p in self.positions)
        if abs(total - 100) > 0.01:  # floats raramente fecham exatos
            raise ValueError(f"Pesos somam {total}%, deveriam somar 100%")
        return self

    def total_by(self, field: str) -> dict[str, float]:
        totals = defaultdict(float)
        for p in self.positions:
            totals[getattr(p, field)] += p.weight
        return dict(totals)


def load_portfolio(path: str) -> Portfolio:
    # utf-8-sig ignora a marca invisível que o PowerShell coloca no início
    text = Path(path).read_text(encoding="utf-8-sig")
    return Portfolio.model_validate_json(text)


if __name__ == "__main__":
    carteira = load_portfolio("data/portfolio.example.json")
    for campo in ("asset_class", "sector", "region"):
        print(campo, carteira.total_by(campo))
