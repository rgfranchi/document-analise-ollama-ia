import pytest
import json
import os
from src.services.template_service import TemplateService
from web.test.mocks.configs import INDEX_TEMPLATES_MOCK


def test_load_templates_success(tmp_path):
    """
    Testa se o TemplateService carrega o arquivo templates.json 
    e injeta o conteúdo dos prompts em .md corretamente.
    """
    # 1. Cria a estrutura de pastas temporária
    config_dir = tmp_path / "config"
    prompts_dir = config_dir / "prompts"
    prompts_dir.mkdir(parents=True)
    
    # 2. Cria o arquivo templates.json no diretório temporário
    templates_file = config_dir / "templates.json"
    with open(templates_file, "w", encoding="utf-8") as f:
        json.dump(INDEX_TEMPLATES_MOCK, f)
        
    # 3. Cria os arquivos .md de prompt
    with open(prompts_dir / "nota.md", "w", encoding="utf-8") as f:
        f.write("Este é o prompt da nota de corretagem.")
        
    with open(prompts_dir / "email.md", "w", encoding="utf-8") as f:
        f.write("Este é o prompt do e-mail.")

    # 4. Instancia o TemplateService apontando para os caminhos temporários
    service = TemplateService(
        templates_path=str(templates_file),
        prompts_dir=str(prompts_dir)
    )
    
    # 5. Verifica se os prompts foram carregados e injetados corretamente
    template_nota = service.get_template("pdf", "nota_corretagem")
    assert template_nota is not None
    assert template_nota["prompt"] == "Este é o prompt da nota de corretagem."
    assert template_nota["name"] == "Nota de Corretagem"
    
    template_email = service.get_template("texto", "email_cripto")
    assert template_email is not None
    assert template_email["prompt"] == "Este é o prompt do e-mail."


def test_load_templates_missing_prompt_file(tmp_path):
    """
    Testa o comportamento quando o arquivo .md do prompt não existe.
    O serviço deve injetar uma mensagem de erro no campo 'prompt'.
    """
    config_dir = tmp_path / "config"
    prompts_dir = config_dir / "prompts"
    prompts_dir.mkdir(parents=True)
    
    templates_file = config_dir / "templates.json"
    with open(templates_file, "w", encoding="utf-8") as f:
        json.dump(INDEX_TEMPLATES_MOCK, f)
        
    # Não criamos o arquivo 'nota.md', apenas o 'email.md'
    with open(prompts_dir / "email.md", "w", encoding="utf-8") as f:
        f.write("Prompt do e-mail.")

    service = TemplateService(
        templates_path=str(templates_file),
        prompts_dir=str(prompts_dir)
    )
    
    template_nota = service.get_template("pdf", "nota_corretagem")
    
    # Verifica se a mensagem de erro foi injetada
    assert "ERRO: Arquivo nota.md não encontrado." in template_nota["prompt"]


def test_load_templates_file_not_found():
    """
    Testa o comportamento quando o arquivo templates.json não existe.
    O serviço deve retornar um dicionário vazio.
    """
    service = TemplateService(
        templates_path="caminho/inexistente/templates.json",
        prompts_dir="caminho/inexistente"
    )
    
    assert service.get_all_templates() == {}
    assert service.get_template("pdf", "nota_corretagem") is None


def test_get_all_templates(tmp_path):
    """
    Testa se o método get_all_templates retorna o formato correto
    para popular os dropdowns do frontend.
    """
    config_dir = tmp_path / "config"
    prompts_dir = config_dir / "prompts"
    prompts_dir.mkdir(parents=True)
    
    templates_file = config_dir / "templates.json"
    with open(templates_file, "w", encoding="utf-8") as f:
        json.dump(INDEX_TEMPLATES_MOCK, f)
        
    with open(prompts_dir / "nota.md", "w", encoding="utf-8") as f:
        f.write("Prompt")
    with open(prompts_dir / "email.md", "w", encoding="utf-8") as f:
        f.write("Prompt")

    service = TemplateService(
        templates_path=str(templates_file),
        prompts_dir=str(prompts_dir)
    )
    
    result = service.get_all_templates()
    
    # Verifica a estrutura retornada
    assert "pdf" in result
    assert result["pdf"]["label"] == "Documentos PDF"
    assert len(result["pdf"]["templates"]) == 1
    assert result["pdf"]["templates"][0]["id"] == "nota_corretagem"
    assert result["pdf"]["templates"][0]["name"] == "Nota de Corretagem"
    
    assert "texto" in result
    assert result["texto"]["templates"][0]["id"] == "email_cripto"


def test_get_template_not_found(tmp_path):
    """
    Testa se get_template retorna None quando a categoria ou o template não existem.
    """
    config_dir = tmp_path / "config"
    config_dir.mkdir()
    templates_file = config_dir / "templates.json"
    with open(templates_file, "w", encoding="utf-8") as f:
        json.dump(INDEX_TEMPLATES_MOCK, f)

    service = TemplateService(
        templates_path=str(templates_file),
        prompts_dir=str(tmp_path)
    )
    
    # Categoria errada
    assert service.get_template("xml", "nota_corretagem") is None
    # Template errado
    assert service.get_template("pdf", "template_inexistente") is None