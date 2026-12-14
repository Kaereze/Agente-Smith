"""Nota que o intermediador manda (Decolar/Hotelbeds): o valor da nota do hotel está ESCRITO na descrição dela.

"Valor referente a taxas e custos no valor 336.64" -> "336,64". Só copia o que está escrito, nunca calcula e nunca usa o total da
nota do intermediador (que pode ser R$ 0,10). Sem a frase, ou com dois valores diferentes, devolve vazio e o João digita.
"""
import base64
import io
import re

_FRASE = re.compile(r"(?i)taxas\s+e\s+custos\s+no\s+valor\s*(?:de\s*)?:?\s*(?:R\$\s*)?(\d[\d.,]*)")


def _dinheiro(escrito):
    """"336.64", "1.336,64" ou "1,336.64" -> "1.336,64". Sem duas casas no fim, não dá para ter certeza: ""."""
    m = re.fullmatch(r"(\d[\d.,]*?)[.,](\d{2})", escrito.rstrip(".,"))
    if not m:
        return ""
    inteiros = int(re.sub(r"\D", "", m.group(1)))
    if not inteiros and m.group(2) == "00":
        return ""
    return f"{inteiros:,}".replace(",", ".") + "," + m.group(2)


def ler_texto(texto):
    """-> {"ok", "valor", "trecho", "motivo"}."""
    texto = str(texto or "")[:60000]
    achados = {}
    for m in _FRASE.finditer(texto):
        valor = _dinheiro(m.group(1))
        if valor:
            achados.setdefault(valor, " ".join(texto[max(0, m.start() - 20):m.end()].split()))
    if len(achados) == 1:
        valor, trecho = next(iter(achados.items()))
        return {"ok": True, "valor": valor, "trecho": trecho, "motivo": ""}
    motivo = ("Há mais de um valor de taxas e custos neste arquivo: confira e digite." if achados
              else "Não achei a frase “taxas e custos no valor” neste arquivo: digite o valor.")
    return {"ok": False, "valor": "", "trecho": "", "motivo": motivo}


def ler_pdf(b64):
    try:
        from pypdf import PdfReader
        leitor = PdfReader(io.BytesIO(base64.b64decode(b64 or "")))
        texto = "\n".join((pagina.extract_text() or "") for pagina in leitor.pages[:5])
    except Exception:   # arquivo estragado, com senha ou que não é PDF
        return {"ok": False, "valor": "", "trecho": "", "motivo": "Não consegui abrir este PDF: digite o valor."}
    return ler_texto(texto)
