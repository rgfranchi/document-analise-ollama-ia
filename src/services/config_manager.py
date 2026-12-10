import json
import os

class ConfigManager:
    def __init__(self, config_path="config/settings.json"):
        self.config_path = config_path
        self.default_settings = {
            "folder_path": "",
            "destination_folder": "",
            "processed_files": [], # <--- Agora é uma lista
            "global_format": {
                "float_separator": ","
            }
        }
        self.settings = self._load_config()

    def _load_config(self):
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return self.default_settings.copy()

    def save_config(self, new_settings: dict):
        self.settings.update(new_settings)
        os.makedirs(os.path.dirname(self.config_path), exist_ok=True)
        with open(self.config_path, "w", encoding="utf-8") as f:
            json.dump(self.settings, f, indent=4, ensure_ascii=False)
        return self.settings

    def get_config(self):
        return self.settings

    def get_global_format(self):
        defaults = {"float_separator": ","}
        return self.settings.get("global_format", defaults)

    # --- NOVOS MÉTODOS ---
    def add_processed_file(self, file_name: str):
        """Adiciona um arquivo à lista de processados."""
        processed = self.settings.get("processed_files", [])
        if file_name not in processed:
            processed.append(file_name)
            self.save_config({"processed_files": processed})

    def get_processed_files(self):
        """Retorna a lista de arquivos processados."""
        return self.settings.get("processed_files", [])