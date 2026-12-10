import time

class TextController:
    def __init__(self, ai_service, formatter_service):
        self.ai = ai_service
        self.formatter = formatter_service

    def process_raw_text(self, text: str, category: str, template_data: dict, model: str):
        if not template_data:
            return {"status": "error", "message": "Template inválido", "data": {}}

        start_time = time.time()
        
        try:
            # 1. Chama a IA
            data = self.ai.extract_data(text, template_data["prompt"], template_data["fields_schema"], model)
            
            # 2. Empacota em uma lista (pois o formatador espera uma lista)
            items = [data]
            
            # 3. Pede para o FormatterService montar a resposta final
            return self.formatter.build_response(items, template_data, start_time, text)
            
        except Exception as e:
            return {"status": "error", "message": str(e), "data": {}}