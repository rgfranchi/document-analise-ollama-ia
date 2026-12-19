import os

import webview
from src.services.config_manager import ConfigManager
from src.services.ai_service import AIService
from src.services.formatter_service import FormatterService
from src.services.template_service import TemplateService
from src.controllers.file_controller import FileController
from src.controllers.text_controller import TextController
from src.controllers.settings_controller import SettingsController

class MainController:
    def __init__(self):
        # Serviços (Coração da aplicação)
        self.config = ConfigManager()
        self.ai = AIService()
        self.formatter = FormatterService(self.config)
        self.template_service = TemplateService()
        
        # Controllers (Orquestradores)
        self.file_ctrl = FileController(self.config, self.ai, self.formatter)
        self.text_ctrl = TextController(self.ai, self.formatter)
        self.settings_ctrl = SettingsController(self.config)
        
    def get_initial_config(self):
        config = self.config.get_config()
        config["templates"] = self.template_service.get_all_templates()
        return config

    # --- DELEGAÇÃO ---
    def select_folder(self): return self.file_ctrl.select_folder()
    def list_files(self, *args): return self.file_ctrl.list_files(*args)
    def preview_pages(self, *args): return self.file_ctrl.preview_pages(*args)
    def save_template_pages(self, *args): return self.file_ctrl.save_template_pages(*args)
    def process_selected_files(self, *args): return self.file_ctrl.process_selected_files(*args)

    def process_raw_text(self, *args): return self.text_ctrl.process_raw_text(*args)

    def get_json_file(self, *args): return self.settings_ctrl.get_json_file(*args)
    def save_json_file(self, *args): return self.settings_ctrl.save_json_file(*args)
    def get_template_data(self, *args): return self.template_service.get_template(*args)

    def list_schema_files(self): return self.settings_ctrl.list_schema_files()
    def get_schema_file(self, *args): return self.settings_ctrl.get_schema_file(*args)
    def save_schema_file(self, *args): return self.settings_ctrl.save_schema_file(*args)
    def delete_schema_file(self, *args): return self.settings_ctrl.delete_schema_file(*args)

    # --- PROMPTS ---
    def list_prompt_files(self): 
        return self.settings_ctrl.list_prompt_files()
    def get_prompt_file(self, filename: str): 
        return self.settings_ctrl.get_prompt_file(filename)
    def save_prompt_file(self, filename: str, content: str): 
        return self.settings_ctrl.save_prompt_file(filename, content)
    def delete_prompt_file(self, filename: str): 
        return self.settings_ctrl.delete_prompt_file(filename)


    # --- CONTROLE DE JANELA ---
    def window_minimize(self): webview.windows[0].minimize()
    def window_toggle_fullscreen(self): webview.windows[0].toggle_fullscreen()
    def window_close(self):
        # Força a saída do processo Python imediatamente.
        # Isso ignora o loop de eventos do WebKit que está causando o travamento.
        os._exit(0)

    def list_ollama_models(self):
        return self.settings_ctrl.list_ollama_models()

    def move_files(self, *args):
        return self.file_ctrl.move_files(*args) 

    def open_test_window(self):
        import webview
        import os
        
        # Verifica se a janela de teste já está aberta para não abrir duplicado
        for w in webview.windows:
            if w.title == "Testes Unitários":
                w.show()
                return

        # Cria a nova janela apontando para o arquivo test.html
        # O caminho é relativo à pasta web/
        webview.create_window(
            title="Testes Unitários",
            url="web/test/test.html",
            width=1000,
            height=800
        )