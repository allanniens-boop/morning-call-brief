"""Baixa o CSV da ETTJ pelo formulario da ANBIMA. Se falhar, mantem o arquivo atual."""
from datetime import timedelta
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from src.ingest.di_parser import parse_ettj

URL = "https://www.anbima.com.br/informacoes/est-termo/CZ-down.asp"


def _post(day) -> bytes:
    form = urlencode({"Idioma": "PT", "Dt_Ref": f"{day:%d/%m/%Y}", "saida": "csv"})
    request = Request(URL, data=form.encode(), headers={"User-Agent": "Mozilla/5.0"})
    with urlopen(request, timeout=30) as response:
        return response.read()


def download_ettj(path, now, post=_post, validate=parse_ettj) -> bool:
    """Tenta de hoje para tras e so grava um arquivo que o parser aceite."""
    temp = path.with_name("ettj_novo.csv")
    path.parent.mkdir(parents=True, exist_ok=True)
    for back in range(8):
        day = now.date() - timedelta(days=back)
        if day.weekday() >= 5:
            continue
        try:
            temp.write_bytes(post(day))
            validate(temp, now)
        except OSError as error:
            print(f"Download da ANBIMA falhou: {error}")
            break
        except ValueError:  # dia sem curva publicada
            continue
        temp.replace(path)
        return True
    temp.unlink(missing_ok=True)
    return False
