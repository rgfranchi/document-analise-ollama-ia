***

# 📄 Projeto: Extração Inteligente de Notas de Corretagem com IA Local

## 🎯 Objetivo do Projeto
Substituir o uso de IAs na nuvem (como DeepSeek) por uma solução **100% local**, capaz de ler notas de corretagem em PDF (com senha), extrair os dados estruturados, aplicar regras de negócio (compra/venda) e formatar o resultado para colar diretamente em planilhas (Google Sheets / Excel).

## 🛠️ Stack de Tecnologia Utilizada
*   **Hardware**: Mac mini M4 (24GB de RAM unificada).
*   **Ambiente**: Python 3.15 isolado em um ambiente virtual (`.venv`) gerenciado pelo VS Code.
*   **Leitura de PDF**: `pymupdf` (fitz).
*   **Inteligência Artificial**: Ollama (rodando localmente) + modelo `qwen2.5:14b`.
*   **Controle de Saída**: JSON Schema + `ollama-python` (biblioteca oficial).

---

## 🗺️ O Caminho das Pedras (O que deu certo e o que falhou)

### ❌ O que não funcionou (e por quê)
1.  **Revenant CLI / Agentes de código**: Agentes que tentam gerar código Python para ler PDFs quebram facilmente por erros de sintaxe e escape no shell. A IA não deve programar para ler o arquivo, ela deve apenas ler o texto.
2.  **`textgleaner` + `qwen3:8b`**: O `qwen3` é um modelo de raciocínio (Thinking). Ele demorou 40 minutos, gastou toda a memória "pensando" e devolveu um JSON incompleto.
3.  **`correpy`**: Biblioteca Python feita para notas B3, mas o layout específico da sua corretora causou erro de índice (`IndexError`). É engessada demais.
4.  **`deepseek-r1:14b` e `qwen2.5-coder:14b`**: Não suportam nativamente e de forma confiável a injeção de JSON Schema (Structured Outputs) no Ollama para tarefas de extração de dados.

### ✅ A Solução Vencedora
1.  **Extração de texto bruto**: Usar o `pymupdf` para abrir o PDF com senha e extrair todo o texto para um arquivo `.txt`.
2.  **IA com Schema Simples**: Usar o modelo **`qwen2.5:14b`** (ou `llama3.1:8b` como alternativa mais rápida). Ele não "pensa" demais e obedece perfeitamente ao formato.
3.  **Regras em Python**: Deixar a IA apenas extrair o JSON cru. As regras de negócio (inverter sinal de compra/venda, formatar decimais) são feitas por um script Python determinístico.

---

## 💻 Código Final (Os 3 Scripts do Fluxo)

### Passo 1: Extrair Texto do PDF (`extrair_texto.py`)
Lê o PDF protegido e salva o texto puro.

```python
import pymupdf

# Configurações do arquivo
file_name = "NotaNegociacao"
caminho_pdf = file_name + ".pdf"
senha_pdf = "880"
arquivo_saida = file_name + ".txt"

# Abre o PDF e autentica
doc = pymupdf.open(caminho_pdf)
if doc.needs_pass:
    doc.authenticate(senha_pdf)

# Extrai o texto
texto_completo = ""
for page in doc:
    texto_completo += page.get_text()

# Salva em TXT
with open(arquivo_saida, "w", encoding="utf-8") as f:
    f.write(texto_completo)

print(f"Texto extraído e salvo em: {arquivo_saida}")
```

### Passo 2: O Schema JSON (`schema_simples.json`)
Instrui a IA sobre o formato exato que ela deve retornar.

```json
{
  "type": "object",
  "properties": {
    "transacoes": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "ativo": {
            "type": "string",
            "description": "Nome completo do ativo (ex: PETROBRAS PN N2)"
          },
          "data": {
            "type": "string",
            "description": "Data da transação no formato DD/MM/AAAA"
          },
          "c_v": {
            "type": "string",
            "enum": ["C", "V"],
            "description": "C para compra, V para venda"
          },
          "quantidade": {
            "type": "integer",
            "description": "Quantidade negociada"
          },
          "valor": {
            "type": "number",
            "description": "Valor total da operação (sem formatação de moeda)"
          }
        },
        "required": ["ativo", "data", "c_v", "quantidade", "valor"]
      }
    }
  },
  "required": ["transacoes"]
}
```

### Passo 3: Chamar o Ollama e Salvar o Resultado (`teste_modelos.py`)
Envia o texto e o schema para a IA e gera um arquivo JSON com os dados e metadados de tempo.

```python
import json
from datetime import datetime
from ollama import chat

# Configurações
modelo = "qwen2.5:14b"

# Carrega arquivos
with open("NotaNegociacao.txt", "r", encoding="utf-8") as f:
    texto_nota = f.read()

with open("schema_simples.json", "r", encoding="utf-8") as f:
    schema = json.load(f)

print(f"Iniciando extração com {modelo}...")
inicio = datetime.now()

# Chamada ao Ollama
resposta = chat(
    model=modelo,
    messages=[{
        'role': 'user',
        'content': f"Extraia as transações desta nota de corretagem. Retorne apenas o JSON.\n\nTexto:\n{texto_nota}"
    }],
    format=schema,
    options={'temperature': 0}
)

fim = datetime.now()
duracao = fim - inicio

# Salva o resultado
dados_extraidos = json.loads(resposta.message.content)
nome_arquivo = f"resultado_{modelo.replace(':', '_')}.json"

resultado_completo = {
    "modelo": modelo,
    "inicio": inicio.strftime('%Y-%m-%d %H:%M:%S'),
    "fim": fim.strftime('%Y-%m-%d %H:%M:%S'),
    "duracao_segundos": duracao.total_seconds(),
    "resposta_json": dados_extraidos
}

with open(nome_arquivo, "w", encoding="utf-8") as f:
    json.dump(resultado_completo, f, ensure_ascii=False, indent=2)

print(f"✅ Concluído em {duracao.total_seconds():.2f}s. Salvo em: {nome_arquivo}")
```

### Passo 4: Gerar Tabela para Copiar e Colar (`gerar_tabela.py`)
Lê o JSON gerado pela IA e aplica a regra de negócio (compra negativa, venda positiva) já formatado com tabs para o Sheets.

```python
import json

arquivo_json = "resultado_qwen2.5_14b.json"

with open(arquivo_json, "r", encoding="utf-8") as f:
    dados = json.load(f)

transacoes = dados.get("resposta_json", {}).get("transacoes", [])

# Cabeçalho
print("ATIVO\tDATA\tVALOR\tQTD")
print("-" * 50)

for t in transacoes:
    ativo = t.get("ativo", "N/A")
    data = t.get("data", "")
    valor = t.get("valor", 0.0)
    qtd = t.get("quantidade", 0)
    c_v = t.get("c_v", "C")

    # Regra de Negócio
    if c_v == "C":
        valor_formatado = f"-{valor:.2f}".replace(".", ",") 
        qtd_formatada = str(qtd)
    else:
        valor_formatado = f"{valor:.2f}".replace(".", ",")  
        qtd_formatada = f"-{qtd}"

    print(f"{ativo}\t{data}\t{valor_formatado}\t{qtd_formatada}")
```

---

## 💡 Principais Aprendizados para o Futuro

1.  **IA não é mágica para leitura de PDF**: O melhor fluxo é *Código lê PDF -> IA lê texto -> Código formata*.
2.  **Modelos "Thinking" (qwen3) são ruins para extração**: Use modelos generalistas rápidos (Qwen 2.5, Llama 3.1).
3.  **Sempre isole o ambiente**: O uso de `venv` no VS Code evitou que dezenas de bibliotecas instaladas quebrassem o sistema operacional do Mac.
4.  **JSON Schema é o segredo**: O parâmetro `format=schema` na biblioteca do Ollama força o modelo a não "conversar" e apenas preencher os dados.

---
*Documento gerado em 27 de Novembro de 2026.*