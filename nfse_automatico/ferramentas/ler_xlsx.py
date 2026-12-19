import re
import sys
import zipfile
import xml.etree.ElementTree as ET

caminho, filtro = sys.argv[1], sys.argv[2]
NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
z = zipfile.ZipFile(caminho)
ss = []
if "xl/sharedStrings.xml" in z.namelist():
    for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("m:si", NS):
        ss.append("".join(t.text or "" for t in si.iter("{%s}t" % NS["m"])))
wb = ET.fromstring(z.read("xl/workbook.xml"))
abas = [s.get("name") for s in wb.find("m:sheets", NS)]
print("abas:", abas)
for i, nome in enumerate(abas, 1):
    sh = ET.fromstring(z.read(f"xl/worksheets/sheet{i}.xml"))
    for row in sh.iter("{%s}row" % NS["m"]):
        cel = []
        for c in row.findall("m:c", NS):
            v = c.find("m:v", NS)
            if v is None:
                continue
            cel.append(ss[int(v.text)] if c.get("t") == "s" else v.text)
        linha = " | ".join(x.strip().replace("\n", " ")[:90] for x in cel)
        if re.search(filtro, linha, re.I):
            print(f"[{nome}] {linha}")
