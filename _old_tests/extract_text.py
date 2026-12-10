import pymupdf

file_name = "NotaNegociacao";
caminho_pdf = file_name + ".pdf"
senha_pdf = "880"
arquivo_saida = file_name + ".txt"

doc = pymupdf.open(caminho_pdf)
if doc.needs_pass:
    doc.authenticate(senha_pdf)

texto_completo = ""
for page in doc:
    texto_completo += page.get_text()

with open(arquivo_saida, "w", encoding="utf-8") as f:
    f.write(texto_completo)

print(f"Texto extraído e salvo em: {arquivo_saida}")