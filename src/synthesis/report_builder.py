"""Monta o Markdown. Números e pesos vêm do código; a IA só interpreta."""
import json
import re

from src.synthesis.prompts import REDUCE

DISCLAIMER = "> Uso educacional e de estudo. Não é recomendação de investimento."


def _block(numbered) -> str:
    return "\n\n".join(
        f"[{n}] {d.title} ({d.published_at:%d/%m/%Y})\n{d.content_text}\n{d.tables_summary}".strip()
        for n, d in numbered) or "(nenhuma)"


def mentions(text: str, words: list[str]) -> bool:
    return any(re.search(rf"(?<!\w){re.escape(w)}(?!\w)", text, re.IGNORECASE) for w in words)


def build_report(anchors, recent, portfolio, keywords, warnings, now, ask=None) -> str:
    docs = anchors + recent
    numbered = list(enumerate(docs, 1))
    analysis, warnings = {}, list(warnings)
    if ask and docs:
        prompt = REDUCE.format(
            exposure=portfolio.total_by("sector"),
            anchors=_block(numbered[:len(anchors)]), recent=_block(numbered[len(anchors):]))
        try:
            analysis = json.loads(ask(prompt, as_json=True))
            if not isinstance(analysis, dict):
                raise ValueError("JSON em formato inesperado")
        except (OSError, ValueError) as error:
            analysis = {}
            warnings.append(f"Análise por IA indisponível: {error}")
        cited = {int(n) for group in re.findall(r"\[([\d,\s]+)\]", json.dumps(analysis))
                 for n in re.findall(r"\d+", group)}
        invalid = sorted(n for n in cited if not 1 <= n <= len(docs))
        if invalid:
            warnings.append(f"A IA citou fontes inexistentes: {invalid}. Desconfie do texto.")

    out = [f"# Morning call brief: {now:%d/%m/%Y %H:%M}", ""]
    out += [f"**Aviso:** {w}\n" for w in warnings]
    out += ["## Resumo executivo", str(analysis.get("resumo", "Sem análise por IA.")), "",
            "## Impacto na carteira",
            "| Ativo | Peso | Setor | Direção | Evidência |", "|---|---|---|---|---|"]
    directions = analysis.get("direcoes")
    directions = directions if isinstance(directions, dict) else {}
    for p in portfolio.positions:
        refs = [f"[{n}]" for n, d in numbered
                if n > len(anchors) and mentions(f"{d.title} {d.content_text}", keywords.get(p.sector, []))]
        evidence = " ".join(refs[:5]) or "sem menção direta"
        direction = directions.get(p.sector, "não avaliada")
        out.append(f"| {p.asset} | {p.weight:g}% | {p.sector} | {direction} | {evidence} |")
    out += ["", "Direção é interpretação da IA. Evidência é busca por palavra-chave.", "",
            "## Âncoras (Focus e curva de juros)"]
    for n, d in numbered[:len(anchors)]:
        out += [f"### [{n}] {d.title} ({d.published_at:%d/%m})", "```", d.tables_summary or d.content_text, "```"]
    out += ["", "## Âncoras x fluxo recente", str(analysis.get("ancora_vs_fluxo", "Não avaliado.")), "",
            "## Geopolítica e riscos", str(analysis.get("geopolitica", "Não avaliado.")), "",
            "## Fontes"]
    out += [f"- [{n}] {d.title} ({d.published_at:%d/%m %H:%M}): {d.citations[0].locator if d.citations else d.source_id}"
            for n, d in numbered]
    return "\n".join(out + ["", DISCLAIMER, ""])
