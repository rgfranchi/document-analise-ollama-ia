import json
from ollama import chat

class AIService:
    def extract_data(self, text: str, prompt_template: str, schema: dict, model_name: str) -> dict:
        response = chat(
            model=model_name,
            messages=[{'role': 'user', 'content': f"{prompt_template}\n\nTexto:\n{text}"}],
            format=schema,
            options={'temperature': 0}
        )
        return json.loads(response.message.content)

# import json
# from ollama import chat

# class AIService:
#     def extract_data(self, text: str, prompt_template: str, schema: dict, model_name: str) -> dict:
#         response = chat(
#             model=model_name,
#             messages=[{'role': 'user', 'content': f"{prompt_template}\n\nTexto:\n{text}"}],
#             format=schema,
#             options={'temperature': 0}
#         )
#         return json.loads(response.message.content)