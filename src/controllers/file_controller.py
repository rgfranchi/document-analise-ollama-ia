import time
import os
import json
import webview
import shutil
from datetime import datetime
from src.services.document_service import DocumentService
from src.services.template_service import TemplateService

class FileController:
    def __init__(self, config_manager, ai_service, formatter_service):
        self.config = config_manager
        self.ai = ai_service
        self.formatter = formatter_service
        self.template_service = TemplateService()

    def select_folder(self):
        window = webview.windows[0]
        result = window.create_file_dialog(webview.FOLDER_DIALOG)
        return result[0] if result else ""

    def list_files(self, folder_path: str, category: str, template_id: str):
        # ... (lógica de listar arquivos permanece igual)
        if not os.path.isdir(folder_path):
            return {"status": "error", "message": "Pasta inválida", "files": []}
        
        template_data = self.template_service.get_template(category, template_id)
        effective_regex = template_data.get("file_regex", ".*\\.pdf") if template_data else ".*\\.pdf"
        
        processed_files = self.config.get_processed_files()
        files = DocumentService.get_files_list(folder_path, effective_regex)
        file_list = [{"name": f, "processed": f in processed_files} for f in files]
        return {"status": "success", "files": file_list}

    def preview_pages(self, file_path: str, category: str, template_id: str):
        # ... (lógica de preview permanece igual)
        try:
            template_data = self.template_service.get_template(category, template_id)
            if not template_data:
                return {"status": "error", "message": "Template inválido."}
                
            effective_password = template_data.get("pdf_password", "")
            page_count = DocumentService.get_pdf_page_count(file_path, effective_password)
            pages_data = []
            for i in range(1, page_count + 1):
                text = DocumentService.extract_text_from_pages(file_path, effective_password, [i])
                pages_data.append({"page": i, "text": text})
            return {"status": "success", "pages": pages_data}
        except Exception as e:
            return {"status": "error", "message": str(e)}

    def save_template_pages(self, category: str, template_id: str, page_numbers: list):
        try:
            path = "config/templates.json"
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            
            # Navega até o template e salva as páginas
            if category in data and "templates" in data[category]:
                if template_id in data[category]["templates"]:
                    data[category]["templates"][template_id]["page_numbers"] = page_numbers
                    
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            
            # Recarrega o serviço para refletir a mudança
            self.template_service = TemplateService()
            
            return {"status": "success", "message": "Páginas salvas com sucesso!"}
        except Exception as e:
            return {"status": "error", "message": str(e)}


    def process_selected_files(self, folder_path: str, file_names: list, category: str, template_data: dict, model: str):
        if not template_data:
            return {"status": "error", "message": "Template inválido", "data": {}}
            
        effective_password = template_data.get("pdf_password", "")
        page_numbers = template_data.get("page_numbers", [])
        
        self.config.save_config({"folder_path": folder_path})

        all_items = []
        errors = []
        
        start_time = time.time() # Inicia o tempo

        for file_name in file_names:
            full_path = os.path.join(folder_path, file_name)
            try:
                total_pages = DocumentService.get_pdf_page_count(full_path, effective_password)
                pages_to_process = page_numbers if page_numbers else list(range(1, total_pages + 1))

                for page_num in pages_to_process:
                    text = DocumentService.extract_text_from_pages(full_path, effective_password, [page_num])
                    page_data = self.ai.extract_data(text, template_data["prompt"], template_data["fields_schema"], model)
                    
                    array_key = template_data.get("output_config", {}).get("array_key", "")
                    
                    if array_key and array_key in page_data:
                        # Tenta pegar a corretora. Se não existir (ex: dividendos), usa o nome do template.
                        corretora = page_data.get("corretora", template_data.get("name", "GERAL")).upper().strip()
                        
                        for item in page_data[array_key]:
                            # Só injeta a corretora se o campo existir no template de saída
                            if "corretora" in [col["key"] for col in template_data["output_config"]["columns"]]:
                                item["corretora"] = corretora
                            all_items.append(item)
                    else:
                        all_items.append(page_data)

                self.config.add_processed_file(file_name)
                    
            except Exception as e:
                errors.append(f"{file_name}: {str(e)}")

        # Monta a resposta final usando o formatador
        response = self.formatter.build_response(all_items, template_data, start_time, f"{len(file_names)} arquivos processados")
        
        # Adiciona a mensagem de erro de arquivos, se houver
        if errors:
            response["message"] += f" (Avisos: {len(errors)} erros de leitura)"
            
        return response

    def move_files(self, source_folder: str, file_names: list, destination_folder: str):
        if not os.path.isdir(destination_folder):
            try:
                os.makedirs(destination_folder, exist_ok=True)
            except Exception as e:
                return {"status": "error", "message": f"Não foi possível criar a pasta de destino: {e}"}

        moved_count = 0
        errors = []

        for file_name in file_names:
            src_path = os.path.join(source_folder, file_name)
            dest_path = os.path.join(destination_folder, file_name)

            try:
                if not os.path.exists(src_path):
                    errors.append(f"{file_name}: não encontrado.")
                    continue

                # Verifica se o arquivo já existe no destino
                if os.path.exists(dest_path):
                    # Cria o prefixo com a data atual (YYYYMMDD)
                    today = datetime.now().strftime("%Y%m%d")
                    new_name = f"{today}_{file_name}"
                    dest_path = os.path.join(destination_folder, new_name)
                    
                    # Se ainda existir (raro), adiciona um contador
                    counter = 1
                    while os.path.exists(dest_path):
                        new_name = f"{today}_{counter}_{file_name}"
                        dest_path = os.path.join(destination_folder, new_name)
                        counter += 1

                shutil.move(src_path, dest_path)
                moved_count += 1
            except Exception as e:
                errors.append(f"{file_name}: {str(e)}")

        msg = f"Movidos {moved_count} arquivos com sucesso."
        if errors:
            msg += f" (Erros: {', '.join(errors)})"

        return {"status": "success", "message": msg}