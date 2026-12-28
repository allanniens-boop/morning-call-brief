from datetime import datetime

import pytest

from src.ingest.bcb_fetcher import to_document
from src.schemas.document import SAO_PAULO

AGORA = datetime(2026, 12, 26, 9, tzinfo=SAO_PAULO)


def test_usa_so_a_data_mais_recente():
    # valores inventados, só para o teste
    rows = [
        {"Data": "2026-12-18", "Reuniao": "R1/2027", "Mediana": 11.0},
        {"Data": "2026-12-11", "Reuniao": "R1/2027", "Mediana": 10.0},
    ]
    doc = to_document(rows, AGORA)
    assert doc.content_text == "R1/2027: mediana 11.00% a.a."
    assert doc.valid_until.date().isoformat() == "2026-12-28"


def test_resposta_vazia_da_erro():
    with pytest.raises(ValueError):
        to_document([], AGORA)
