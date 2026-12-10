import json
import os
import urllib.request
from src.services.template_service import TemplateService

class SettingsController:
    def __init__(self, config_manager):
        self.config = config_manager
        self.template_service = TemplateService()

    def get_json_file(self, filename: str):
        """Lê qualquer arquivo da pasta config/"""
        path = f"config/{filename}.json"
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        return {}

    def save_json_file(self, filename: str, new_json_data: dict):
        path = f"config/{filename}.json"
        try:
            # Se for o settings.json, remove a chave 'templates' antes de salvar
            if filename == "settings" and "templates" in new_json_data:
                del new_json_data["templates"]

            if filename == "settings":
                if os.path.exists(path):
                    with open(path, "r", encoding="utf-8") as f:
                        existing_data = json.load(f)
                    existing_data.update(new_json_data)
                    new_json_data = existing_data

            with open(path, "w", encoding="utf-8") as f:
                json.dump(new_json_data, f, indent=2, ensure_ascii=False)
            
            if filename == "templates":
                self.template_service = TemplateService()
                
            return {"status": "success", "message": f"{filename}.json salvo com sucesso!"}
        except Exception as e:
            return {"status": "error", "message": str(e)}

    def save_schema_file(self, filename: str, new_json_data: dict):
        path = os.path.join("config", "schemas", filename)
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                json.dump(new_json_data, f, indent=2, ensure_ascii=False)
            return {"status": "success", "message": f"{filename} salvo!"}
        except Exception as e:
            return {"status": "error", "message": str(e)}

    def delete_schema_file(self, filename: str):
        path = os.path.join("config", "schemas", filename)
        try:
            if os.path.exists(path):
                os.remove(path)
                return {"status": "success", "message": "Arquivo excluído."}
            return {"status": "error", "message": "Arquivo não encontrado."}
        except Exception as e:
            return {"status": "error", "message": str(e)}
        
    def list_schema_files(self):
        schemas_dir = "config/schemas"
        if not os.path.exists(schemas_dir):
            os.makedirs(schemas_dir, exist_ok=True)
            return []
        return sorted([f for f in os.listdir(schemas_dir) if f.endswith(".json")])

    def get_schema_file(self, filename: str):
        path = os.path.join("config", "schemas", filename)
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        return {}

    def save_schema_file(self, filename: str, new_json_data: dict):
        path = os.path.join("config", "schemas", filename)
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                json.dump(new_json_data, f, indent=2, ensure_ascii=False)
            return {"status": "success", "message": f"{filename} salvo com sucesso!"}
        except Exception as e:
            return {"status": "error", "message": str(e)}

    def delete_schema_file(self, filename: str):
        path = os.path.join("config", "schemas", filename)
        try:
            if os.path.exists(path):
                os.remove(path)
                return {"status": "success", "message": "Arquivo excluído."}
            return {"status": "error", "message": "Arquivo não encontrado."}
        except Exception as e:
            return {"status": "error", "message": str(e)}

    # --- CRUD DE PROMPTS (PADRONIZADO) ---
    def list_prompt_files(self):
        prompts_dir = os.path.join("config", "prompts")
        if not os.path.exists(prompts_dir):
            os.makedirs(prompts_dir, exist_ok=True)
            return []
        return sorted([f for f in os.listdir(prompts_dir) if f.endswith(".md")])

    def get_prompt_file(self, filename: str):
        path = os.path.join("config", "prompts", filename)
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                return {"status": "success", "content": f.read()}
        return {"status": "error", "message": f"Arquivo '{filename}' não encontrado."}

    def save_prompt_file(self, filename: str, content: str):
        path = os.path.join("config", "prompts", filename)
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                f.write(content)
            return {"status": "success", "message": f"Prompt '{filename}' salvo com sucesso!"}
        except Exception as e:
            return {"status": "error", "message": str(e)}

    def delete_prompt_file(self, filename: str):
        path = os.path.join("config", "prompts", filename)
        try:
            if os.path.exists(path):
                os.remove(path)
                return {"status": "success", "message": f"Prompt '{filename}' excluído."}
            return {"status": "error", "message": "Arquivo não encontrado."}
        except Exception as e:
            return {"status": "error", "message": str(e)}


    def list_ollama_models(self):
        try:
            with urllib.request.urlopen("http://localhost:11434/api/tags", timeout=5) as response:
                if response.status == 200:
                    data = json.loads(response.read().decode())
                    models = [m.get("name") for m in data.get("models", [])]
                    return sorted(models)
        except Exception as e:
            print(f"Erro ao buscar modelos do Ollama: {e}")
        return []   