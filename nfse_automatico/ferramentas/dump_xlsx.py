import pathlib
import sys
import zipfile
import xml.etree.ElementTree as ET

caminho, saida = sys.argv[1], pathlib.Path(sys.argv[2])
saida.mkdir(exist_ok=True)
M = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
z = zipfile.ZipFile(caminho)
ss = []
if "xl/sharedStrings.xml" in z.namelist():
    for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall(M + "si"):
        ss.append("".join(t.text or "" for t in si.iter(M + "t")))
wb = ET.fromstring(z.read("xl/workbook.xml"))
nomes = [s.get("name") for s in wb.find(M + "sheets")]
for i, nome in enumerate(nomes, 1):
    sh = ET.fromstring(z.read(f"xl/worksheets/sheet{i}.xml"))
    linhas = []
    for row in sh.iter(M + "row"):
        cel = []
        for c in row.findall(M + "c"):
            v = c.find(M + "v")
            if v is None:
                continue
            cel.append((ss[int(v.text)] if c.get("t") == "s" else v.text).replace("\n", " ").strip())
        if cel:
            linhas.append(" | ".join(cel))
    arq = saida / (f"{i}_" + "".join(ch if ch.isalnum() else "_" for ch in nome) + ".txt")
    arq.write_text("\n".join(linhas), encoding="utf-8")
    print(f"{arq.name}: {len(linhas)} linhas")
