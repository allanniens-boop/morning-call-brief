import pytest
from pydantic import ValidationError

from src.portfolio.loader import Portfolio, load_portfolio

EXEMPLO = "data/portfolio.example.json"


def test_agrega_por_classe():
    totais = load_portfolio(EXEMPLO).total_by("asset_class")
    assert totais == {"renda_fixa": 55, "acoes": 45}


@pytest.mark.parametrize("peso", [95, 105])
def test_rejeita_soma_diferente_de_100(peso):
    posicao = dict(asset="X", weight=50, asset_class="a", sector="s", region="r")
    outra = posicao | {"weight": peso - 50}
    with pytest.raises(ValidationError):
        Portfolio(positions=[posicao, outra])
