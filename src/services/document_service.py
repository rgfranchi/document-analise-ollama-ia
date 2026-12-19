import pymupdf
import re
import os
import json

class DocumentService:
    @staticmethod
    def extract_text_from_pdf(file_path: str, password: str) -> str:
        doc = pymupdf.open(file_path)
        # Só tenta autenticar se o PDF exigir senha
        if doc.needs_pass:
            if password:
                if not doc.authenticate(password):
                    raise ValueError(f"Senha incorreta: {os.path.basename(file_path)}")
            else:
                raise ValueError(f"O arquivo exige senha, mas nenhuma foi fornecida no template.")
                
        text = ""
        for page in doc:
            text += page.get_text()
        return DocumentService.normalize_whitespace(text)

    @staticmethod
    def get_files_list(folder_path: str, regex_pattern: str) -> list:
        if not os.path.isdir(folder_path):
            return []
        files = [f for f in os.listdir(folder_path) if re.match(regex_pattern, f)]
        files.sort()
        return files

    @staticmethod
    def map_asset_name(original_name: str) -> str:
        mapping_path = "config/asset_mapping.json"
        if not os.path.exists(mapping_path):
            return original_name
            
        with open(mapping_path, "r", encoding="utf-8") as f:
            mapping = json.load(f)

        mapping = {DocumentService.normalize_whitespace(k).strip(): v for k, v in mapping.items()}

        if original_name in mapping:
            return mapping[original_name]
            
        for key, ticker in mapping.items():
            if key.lower() in original_name.lower():
                return ticker
                
        return original_name

    @staticmethod
    def get_pdf_page_count(file_path: str, password: str) -> int:
        doc = pymupdf.open(file_path)
        if doc.needs_pass:
            if password and not doc.authenticate(password):
                raise ValueError("Senha incorreta")
            elif not password:
                raise ValueError("PDF protegido, mas sem senha no template.")
        return len(doc)

    @staticmethod
    def extract_text_from_pages(file_path: str, password: str, page_numbers: list) -> str:
        doc = pymupdf.open(file_path)
        if doc.needs_pass:
            if password and not doc.authenticate(password):
                raise ValueError("Senha incorreta")
                
        text = ""
        # Se page_numbers for vazio, lê o documento todo
        if not page_numbers:
            for page in doc:
                text += page.get_text()
        else:
            for page_num in page_numbers:
                # page_numbers é 1-indexed (Página 1, 2, etc), pymupdf é 0-indexed
                if 0 <= (page_num - 1) < len(doc):
                    page = doc.load_page(page_num - 1)
                    text += f"\n--- Página {page_num} ---\n"
                    text += page.get_text()
        return DocumentService.normalize_whitespace(text)

    @staticmethod
    def normalize_whitespace(text: str) -> str:
        """Colapsa múltiplos espaços/tabs em um único espaço, preservando quebras de linha."""
        lines = text.splitlines()
        normalized = [re.sub(r"[ \t]{2,}", " ", line).strip() for line in lines]
        return "\n".join(normalized)    