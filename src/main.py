"""Orquestrador: coleta, filtra, analisa e grava o relatório."""
import argparse
import os
import xml.etree.ElementTree as ET
from datetime import date, datetime
from pathlib import Path

import yaml

from src.delivery.notifier import save_report
from src.ingest.anbima_download import download_ettj
from src.ingest.bcb_fetcher import fetch_selic, to_document
from src.ingest.di_parser import parse_ettj
from src.ingest.feeds import fetch_feed
from src.ingest.macro_store import get_latest
from src.portfolio.loader import load_portfolio
from src.schemas.document import SAO_PAULO, Citation, NormalizedDocument
from src.synthesis import gemini, prompts
from src.synthesis.context_builder import (is_valid, load_store, recent_docs, save_new,
                                           window_start)
from src.synthesis.curva import variation
from src.synthesis.filtros import relevant
from src.synthesis.report_builder import build_report

STORE = Path("data/normalized/docs.jsonl")


def make_doc(source, item, text, now):
    return NormalizedDocument(
        source_id=source["id"], title=item["title"], cadence="daily",
        category=source["category"], published_at=item["published"], collected_at=now,
        content_text=text, citations=[Citation(locator=item["url"])])


def collect_flow(config, now, use_ai, warnings):
    holidays = {date.fromisoformat(d) for d in config["holidays"]}
    start = window_start(now, holidays)
    known = {c.locator for d in load_store(STORE) for c in d.citations}
    sources = list(config["sources"])
    docs, videos = [], []

    for source in sources:
        try:
            items = [i for i in fetch_feed(source) if start <= i["published"] <= now]
        except (OSError, ValueError, ET.ParseError) as error:
            warnings.append(f"Fonte {source['id']} falhou: {error}")
            continue
        items.sort(key=lambda i: i["published"], reverse=True)
        if "youtube_channel_id" in source:
            videos += [(source, i) for i in items[:1]]
        else:
            limit = config["max_news_per_source"]
            docs += [make_doc(source, i, i["summary"] or i["title"], now) for i in items[:limit]]

    manual = Path("data/videos.txt")  # um link do YouTube por linha
    if manual.exists():
        for url in manual.read_text(encoding="utf-8-sig").split():
            source = {"id": "video_manual", "category": "morning_call"}
            videos.append((source, {"title": f"Vídeo {url}", "url": url, "published": now}))

    pending = [(s, i) for s, i in videos if i["url"] not in known]  # não paga cota duas vezes
    if pending and not use_ai:
        warnings.append(f"{len(pending)} vídeo(s) não processado(s): sem IA.")
    elif use_ai:
        for source, item in pending[:config["max_videos_per_run"]]:
            print("Analisando vídeo:", item["url"])
            try:
                text = gemini.ask(prompts.MAP_VIDEO, video_url=item["url"])
                docs.append(make_doc(source, item, text, now))
            except (OSError, ValueError) as error:
                warnings.append(f"Vídeo {item['url']} falhou: {error}")
    return docs, holidays


def collect_anchors(now, warnings):
    jobs = {
        "Focus": ("data/macro_store/bcb_latest.json",
                  lambda: to_document(fetch_selic(), now)),
        "Curva ANBIMA": ("data/macro_store/di_latest.json",
                         lambda: parse_ettj(Path("data/reports_raw/ettj.csv"), now)),
    }
    anchors = []
    for name, (path, fetch) in jobs.items():
        doc, status = get_latest(Path(path), fetch, now)
        if not is_valid(doc, now):
            warnings.append(f"{name} indisponível ou vencido; ficou fora do relatório.")
            continue
        if status == "salvo":
            warnings.append(f"{name}: usando cópia salva de {doc.published_at:%d/%m}.")
        anchors.append(doc)
    return anchors


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--sem-ia", action="store_true", help="não chama o Gemini")
    parser.add_argument("--dry-run", action="store_true",
                        help="mostra na tela, sem IA e sem gravar notícias ou relatório")
    args = parser.parse_args()

    gemini.load_env()
    now = datetime.now(SAO_PAULO)
    config = yaml.safe_load(Path("config/sources.yaml").read_text(encoding="utf-8-sig"))
    rules = yaml.safe_load(Path("config/filtros.yaml").read_text(encoding="utf-8-sig"))
    config["max_news_per_source"] = rules["max_news_per_source"]
    real = Path("data/portfolio.json")  # sua carteira, fora do Git
    portfolio = load_portfolio(str(real if real.exists() else "data/portfolio.example.json"))

    use_ai = bool(os.environ.get("GEMINI_API_KEY")) and not (args.sem_ia or args.dry_run)
    warnings = [] if use_ai else ["Rodando sem IA."]
    new_docs, holidays = collect_flow(config, now, use_ai, warnings)
    if args.dry_run:
        docs = load_store(STORE) + new_docs
    else:
        print("Documentos novos:", save_new(STORE, new_docs))
        docs = load_store(STORE)

    if not args.dry_run and not download_ettj(Path("data/reports_raw/ettj.csv"), now):
        warnings.append("Curva nova indisponivel; usando o arquivo atual.")
    anchors = collect_anchors(now, warnings)
    for doc in anchors:
        if doc.category == "di_rates":
            if (doc.valid_until.date() - now.date()).days <= 1:
                warnings.append(f"A curva vence em {doc.valid_until:%d/%m}. Baixe um CSV novo.")
            if not args.dry_run:
                doc.tables_summary += "\n" + variation(doc, Path("data/macro_store/curva_hist.json"))
    recent = recent_docs(docs, now, holidays)
    kept = relevant(recent, config["keywords"], rules)
    print(f"Notícias na janela: {len(recent)} | relevantes: {len(kept)}")
    report = build_report(anchors, kept,
                          portfolio, config["keywords"], warnings, now,
                          ask=gemini.ask if use_ai else None)
    if args.dry_run:
        print(report)
    else:
        print("Relatório:", save_report(report, now))


if __name__ == "__main__":
    main()
