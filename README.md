# morning-call-brief

Gera um relatório em `data/reports/` cruzando Focus, curva de juros, notícias e vídeos com a carteira.

## Como o dado percorre o projeto
| Arquivo | O que faz |
|---|---|
| `config/sources.yaml` | fontes, feriados e palavras-chave por setor |
| `src/ingest/feeds.py` | lê notícias (RSS) e vídeos novos de canais |
| `src/synthesis/gemini.py` | envia pedidos ao Gemini (e "assiste" aos vídeos) |
| `src/synthesis/context_builder.py` | janela de datas, duplicatas, correções e validade |
| `src/synthesis/prompts.py` | o que se pede à IA |
| `src/synthesis/report_builder.py` | tabela da carteira (código) e análise (IA) |
| `src/delivery/notifier.py` | grava o relatório |
| `src/main.py` | liga tudo |

## Comandos
    python -m src.main --dry-run   # mostra na tela, sem IA
    python -m src.main --sem-ia    # grava o relatório, sem IA
    python -m src.main             # completo (precisa da chave no .env)

## Uso diário
- Curva: baixe o CSV da ANBIMA em `data/reports_raw/ettj.csv` (vale por 5 dias).
- Vídeo avulso: um link do YouTube por linha em `data/videos.txt`.
- Carteira real (opcional): `data/portfolio.json`. Fica fora do Git. Só os pesos por setor vão para a IA.

## Limites
- Citações: o código só confere se o número da fonte existe, não se a frase é verdadeira.
- A curva é a ETTJ (títulos públicos), não a curva DI da B3.
- Ainda de fora: curva B3, envio por e-mail/Telegram, HTML, transcrição com Whisper e agendamento.
