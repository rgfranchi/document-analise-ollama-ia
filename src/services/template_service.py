import json
import os

class TemplateService:
    def __init__(self, templates_path="config/templates.json", prompts_dir="config/prompts"):
        self.templates_path = templates_path
        self.prompts_dir = prompts_dir
        self.data = self._load_templates()

    def _load_templates(self):
        if not os.path.exists(self.templates_path):
            return {}

        with open(self.templates_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        # Varre todas as categorias e templates para carregar os prompts em .md
        for category in data.values():
            for template in category.get("templates", {}).values():
                prompt_file = template.get("prompt_file")
                if prompt_file:
                    prompt_path = os.path.join(self.prompts_dir, prompt_file)
                    if os.path.exists(prompt_path):
                        with open(prompt_path, "r", encoding="utf-8") as pf:
                            template["prompt"] = pf.read()
                    else:
                        template["prompt"] = f"ERRO: Arquivo {prompt_file} não encontrado."
        
        return data

    def get_all_templates(self):
        result = {}
        for category, content in self.data.items():
            templates_list = []
            for t_id, t_info in content.get("templates", {}).items():
                templates_list.append({"id": t_id, "name": t_info.get("name", t_id)})
            result[category] = {
                "label": content.get("label", category),
                "templates": templates_list
            }
        return result

    def get_template(self, category: str, template_id: str):
        return self.data.get(category, {}).get("templates", {}).get(template_id, None)