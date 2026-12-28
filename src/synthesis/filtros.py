"""Tira o ruído antes de o relatório e a IA verem as notícias."""
from src.synthesis.report_builder import mentions


def relevant(docs, keywords: dict, rules: dict):
    words = [w for group in keywords.values() for w in group] + rules["macro"]
    kept = []
    for doc in docs:
        text = f"{doc.title} {doc.content_text}"
        if doc.citations and "youtu" in doc.citations[0].locator:
            kept.append(doc)  # vídeo foi escolhido por você
        elif mentions(doc.title, rules["ignorar"]):
            continue
        elif mentions(text, words) or (
                doc.category == "geopolitics" and mentions(text, rules["geopolitica"])):
            kept.append(doc)
    return kept
