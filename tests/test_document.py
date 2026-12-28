from datetime import datetime

import pytest
from pydantic import ValidationError

from src.schemas.document import SAO_PAULO, NormalizedDocument


def make(**changes):
    data = dict(
        source_id="banco_x", title="Cenário DI", cadence="daily", category="di_rates",
        published_at=datetime(2026, 12, 23, 8, tzinfo=SAO_PAULO),
        collected_at=datetime(2026, 12, 23, 9, tzinfo=SAO_PAULO),
        content_text="Taxa: 13,10%",
    )
    return NormalizedDocument(**(data | changes))


def test_correcao_mantem_chave_e_muda_versao():
    original, fixed = make(), make(content_text="Taxa: 13,01%")
    assert original.doc_key == fixed.doc_key
    assert original.doc_id != fixed.doc_id


def test_mesmo_conteudo_gera_mesmo_id():
    assert make().doc_id == make(content_text="Taxa:   13,10%\n").doc_id


def test_data_sem_fuso_e_rejeitada():
    with pytest.raises(ValidationError):
        make(published_at=datetime(2026, 12, 23, 8))
        