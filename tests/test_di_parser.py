from datetime import datetime

import pytest

from src.ingest.di_parser import VERTICES, parse_ettj
from src.schemas.document import SAO_PAULO

AGORA = datetime(2026, 12, 26, 9, tzinfo=SAO_PAULO)


def escreve(tmp_path, vertices):
    linhas = ["24/12/2026;Beta 1"]
    linhas += [f"{v:,}".replace(",", ".") + ";7,0000;13,5000;6,0000" for v in vertices]
    arquivo = tmp_path / "ettj.csv"
    arquivo.write_text("\n".join(linhas), encoding="latin-1")
    return arquivo


def test_le_data_e_milhar(tmp_path):
    doc = parse_ettj(escreve(tmp_path, VERTICES), AGORA)
    assert doc.published_at.date().isoformat() == "2026-12-24"
    assert "2394 d.u.: pre 13.50%" in doc.tables_summary


def test_arquivo_incompleto_da_erro(tmp_path):
    with pytest.raises(ValueError):
        parse_ettj(escreve(tmp_path, [252]), AGORA)
