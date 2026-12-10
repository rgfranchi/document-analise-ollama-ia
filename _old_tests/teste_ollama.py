import json
import time
from datetime import datetime
from ollama import chat

# --- CONFIGURAÇÃO ---
# Coloque aqui os modelos que você quer testar
modelos_para_testar = [
    # "qwen3:8b", 
    # "llama3.1:8b"
    # "deepseek-r1:14b",
    # "qwen2.5-coder:14b",
    "qwen2.5:14b"
]

# --- CARREGAMENTO DOS ARQUIVOS ---
print("Carregando arquivos...")
with open("NotaNegociacao.txt", "r", encoding="utf-8") as f:
    texto_nota = f.read()

with open("schema_simples.json", "r", encoding="utf-8") as f:
    schema = json.load(f)

print(f"Texto da nota: {len(texto_nota)} caracteres.")
print("Iniciando os testes...\n")

# --- LOOP DE TESTES ---
for modelo in modelos_para_testar:
    print("="*50)
    print(f"🤖 Testando modelo: {modelo}")
    
    # 1. Marca o tempo de início
    inicio = datetime.now()
    print(f"⏱️  Início: {inicio.strftime('%Y-%m-%d %H:%M:%S')}")
    
    try:
        # 2. Chama o Ollama
        resposta = chat(
            model=modelo,
            messages=[{
                'role': 'user',
                'content': f"Extraia os dados desta nota de corretagem:\n\n{texto_nota}"
            }],
            format=schema,
            options={'temperature': 0}
        )
        
        # 3. Marca o tempo de fim
        fim = datetime.now()
        duracao = fim - inicio
        
        print(f"✅ Fim: {fim.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"⏳ Duração total: {duracao.total_seconds():.2f} segundos")
        
        # 4. Salva o resultado em um arquivo com o nome do modelo
        nome_arquivo = f"resultado_{modelo.replace(':', '_')}.json"
        
        # Cria um dicionário com os metadados de tempo e a resposta
        resultado_completo = {
            "modelo": modelo,
            "inicio_execucao": inicio.strftime('%Y-%m-%d %H:%M:%S'),
            "fim_execucao": fim.strftime('%Y-%m-%d %H:%M:%S'),
            "duracao_segundos": duracao.total_seconds(),
            "resposta_json": json.loads(resposta.message.content) # Salva o JSON já parseado
        }
        
        with open(nome_arquivo, "w", encoding="utf-8") as f:
            json.dump(resultado_completo, f, ensure_ascii=False, indent=2)
            
        print(f"💾 Resultado salvo em: {nome_arquivo}")
        
        # Mostra um resumo do que foi extraído (só para conferência rápida)
        dados = json.loads(resposta.message.content)
        qtd_transacoes = len(dados.get("negocios_realizados", []))
        print(f"📊 Transações extraídas: {qtd_transacoes}")
        
    except Exception as e:
        fim = datetime.now()
        duracao = fim - inicio
        print(f"❌ ERRO: {e}")
        print(f"⏳ Duração até o erro: {duracao.total_seconds():.2f} segundos")
    
    print("\n")

print("Testes concluídos!")