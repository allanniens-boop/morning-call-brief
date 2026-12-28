"""Contrato único que toda fonte entrega antes do Map-Reduce."""
import hashlib
from datetime import datetime
from typing import Literal
from zoneinfo import ZoneInfo

from pydantic import AwareDatetime, BaseModel, Field, computed_field, field_validator

SAO_PAULO = ZoneInfo("America/Sao_Paulo")


def _hash(text: str) -> str:
    # Ignora diferenças de espaço e quebra de linha, que não mudam o conteúdo.
    clean = " ".join(text.split())
    return hashlib.sha256(clean.encode("utf-8")).hexdigest()[:12]


class Citation(BaseModel):
    locator: str  # "00:12:35" (vídeo) ou "p. 4, tabela 2" (PDF)
    excerpt: str = ""


class NormalizedDocument(BaseModel):
    source_id: str
    title: str  # acréscimo ao spec: separa publicações do mesmo dia
    cadence: Literal["daily", "weekly", "monthly", "event"]
    category: Literal["morning_call", "geopolitics", "di_rates", "bcb_report"]
    published_at: AwareDatetime  # data sem fuso é rejeitada
    collected_at: AwareDatetime  # acréscimo ao spec: ordena as versões
    valid_until: AwareDatetime | None = None
    content_text: str = Field(min_length=1)
    tables_summary: str = ""
    citations: list[Citation] = Field(default_factory=list)

    @field_validator("published_at", "collected_at", "valid_until")
    @classmethod
    def to_sao_paulo(cls, value: datetime | None) -> datetime | None:
        return value.astimezone(SAO_PAULO) if value else None

    @computed_field
    @property
    def doc_key(self) -> str:
        """Qual publicação é. Não muda quando o banco a corrige."""
        day = self.published_at.date().isoformat()
        return f"{self.source_id}:{day}:{_hash(self.title.lower())}"

    @computed_field
    @property
    def doc_id(self) -> str:
        """Qual versão é. Muda se o texto ou as tabelas mudarem."""
        return f"{self.doc_key}:{_hash(self.content_text + self.tables_summary)}"
    