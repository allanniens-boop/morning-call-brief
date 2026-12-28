from datetime import datetime, timedelta

from src.ingest.bcb_fetcher import to_document
from src.ingest.macro_store import get_latest
from src.schemas.document import SAO_PAULO

AGORA = datetime(2026, 12, 26, 9, tzinfo=SAO_PAULO)
ROWS = [{"Data": "2026-12-18", "Reuniao": "R1/2027", "Mediana": 11.0}]


def sem_internet():
    raise OSError("sem rede")


def test_usa_o_salvo_so_enquanto_valido(tmp_path):
    arquivo = tmp_path / "bcb.json"
    assert get_latest(arquivo, lambda: to_document(ROWS, AGORA), AGORA)[1] == "novo"
    assert get_latest(arquivo, sem_internet, AGORA)[1] == "salvo"
    depois = AGORA + timedelta(days=10)
    assert get_latest(arquivo, sem_internet, depois) == (None, "indisponivel")
