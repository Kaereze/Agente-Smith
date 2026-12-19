import pathlib
import sys

from pypdf import PdfReader

origem = pathlib.Path(sys.argv[1])
destino = pathlib.Path(sys.argv[2])
destino.mkdir(exist_ok=True)
for pdf in sorted(origem.glob("*.pdf")):
    if pdf.stat().st_size > 10_000_000:      # os guias de tela (7 e 14 MB) são só imagens de tela
        print("pulado (guia de tela):", pdf.name)
        continue
    leitor = PdfReader(str(pdf))
    texto = "\n".join(f"\n=== PÁGINA {i} ===\n" + (p.extract_text() or "") for i, p in enumerate(leitor.pages, 1))
    (destino / (pdf.stem + ".txt")).write_text(texto, encoding="utf-8")
    print(f"{pdf.name}: {len(leitor.pages)} páginas, {len(texto)} letras")
