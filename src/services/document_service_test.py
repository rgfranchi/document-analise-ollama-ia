import pytest
import os
import json
from unittest.mock import patch, MagicMock, mock_open

from src.services.document_service import DocumentService
from web.test.mocks.configs import ASSET_MAPPING_MOCK


# --- Testes de Leitura de PDF (Mockando o PyMuPDF) ---

@patch('src.services.document_service.pymupdf.open')
def test_extract_text_from_pdf_success(mock_open):
    """
    Testa a extração de texto de um PDF normal (sem senha).
    O PyMuPDF é mockado para não depender de um arquivo PDF real.
    """
    # Configura o mock para simular um PDF de 2 páginas
    mock_doc = MagicMock()
    mock_doc.needs_pass = False # Não precisa de senha
    mock_page1 = MagicMock()
    mock_page1.get_text.return_value = "Texto da página 1. "
    mock_page2 = MagicMock()
    mock_page2.get_text.return_value = "Texto da página 2."
    
    # Simula a iteração 'for page in doc'
    mock_doc.__iter__.return_value = [mock_page1, mock_page2]
    mock_open.return_value = mock_doc

    result = DocumentService.extract_text_from_pdf("fake.pdf", "")
    
    assert result == "Texto da página 1. Texto da página 2."
    mock_open.assert_called_once_with("fake.pdf")


@patch('src.services.document_service.pymupdf.open')
def test_extract_text_from_pdf_with_password(mock_open):
    """
    Testa a extração quando o PDF exige senha e a senha está correta.
    """
    mock_doc = MagicMock()
    mock_doc.needs_pass = True
    mock_doc.authenticate.return_value = True # Autenticação bem-sucedida
    mock_doc.__iter__.return_value = [MagicMock(get_text=lambda: "Conteúdo Seguro")]
    mock_open.return_value = mock_doc

    result = DocumentService.extract_text_from_pdf("fake.pdf", "senha123")
    
    assert result == "Conteúdo Seguro"
    mock_doc.authenticate.assert_called_once_with("senha123")


@patch('src.services.document_service.pymupdf.open')
def test_extract_text_from_pdf_wrong_password(mock_open):
    """
    Testa se uma exceção é lançada quando a senha está errada.
    """
    mock_doc = MagicMock()
    mock_doc.needs_pass = True
    mock_doc.authenticate.return_value = False # Senha errada
    mock_open.return_value = mock_doc

    with pytest.raises(ValueError, match="Senha incorreta"):
        DocumentService.extract_text_from_pdf("fake.pdf", "senha_errada")


@patch('src.services.document_service.pymupdf.open')
def test_extract_text_from_pages(mock_open):
    """
    Testa a extração de páginas específicas (ex: página 2).
    """
    mock_doc = MagicMock()
    mock_doc.needs_pass = False
    mock_doc.__len__.return_value = 3 # Finge ter 3 páginas
    
    mock_page2 = MagicMock()
    mock_page2.get_text.return_value = "Texto da página 2."
    
    # O load_page(1) retorna a página 2 (índice 1)
    mock_doc.load_page.return_value = mock_page2
    mock_open.return_value = mock_doc

    result = DocumentService.extract_text_from_pages("fake.pdf", "", [2])
    
    assert "--- Página 2 ---\nTexto da página 2." in result
    mock_doc.load_page.assert_called_once_with(1) # Verifica se pediu o índice 1


# --- Testes de Listagem de Arquivos ---

def test_get_files_list_valid(tmp_path):
    """
    Testa a listagem de arquivos com um regex em uma pasta temporária real.
    """
    # Cria arquivos temporários
    (tmp_path / "Nota_01.pdf").touch()
    (tmp_path / "Nota_02.pdf").touch()
    (tmp_path / "Contrato.docx").touch() # Não deve ser listado

    files = DocumentService.get_files_list(str(tmp_path), r".*\.pdf")
    
    assert len(files) == 2
    assert files == ["Nota_01.pdf", "Nota_02.pdf"] # Verifica se estão ordenados


def test_get_files_list_invalid_folder():
    """
    Testa se retorna lista vazia quando a pasta não existe.
    """
    files = DocumentService.get_files_list("/pasta/inexistente", r".*\.pdf")
    assert files == []


# --- Testes de De/Para (Mapeamento de Ativos) ---

def test_map_asset_name(tmp_path):
    """
    Testa o mapeamento de ativos usando o mock_open para simular
    a leitura do arquivo JSON sem depender do arquivo real.
    """
    # 1. Criamos o conteúdo JSON que será "lido"
    mock_json_content = json.dumps(ASSET_MAPPING_MOCK)
    
    # 2. Mockamos o 'os.path.exists' para True e o 'open' para retornar o conteúdo
    with patch('src.services.document_service.os.path.exists', return_value=True), \
         patch('builtins.open', mock_open(read_data=mock_json_content)):
        
        # Teste 1: Correspondência Exata
        assert DocumentService.map_asset_name("BBSEGURIDADE ON NM") == "BBSE3"
        
        # Teste 2: Correspondência Parcial (Case Insensitive)
        # "INVESTRARA11 CI" contém "INVESTRARA11"
        assert DocumentService.map_asset_name("INVESTRARA11 CI") == "RARA11"
        
        # Teste 3: Nome não encontrado (deve retornar o original)
        assert DocumentService.map_asset_name("ATIVO DESCONHECIDO") == "ATIVO DESCONHECIDO"


def test_map_asset_name_no_file():
    """
    Testa o comportamento quando o arquivo asset_mapping.json não existe.
    O serviço deve retornar o nome original.
    """
    # Mockamos os.path.exists para False
    with patch('src.services.document_service.os.path.exists', return_value=False):
        assert DocumentService.map_asset_name("QUALQUER ATIVO") == "QUALQUER ATIVO"


def test_map_asset_name_partial_match():
    """
    Testa o mapeamento quando o nome contém a chave (busca parcial).
    Ex: "INVESTRARA11 CI" contém "INVESTRARA11".
    """
    with patch('src.services.document_service.os.path.exists', return_value=True), \
         patch('builtins.open', mock_open(read_data=json.dumps(ASSET_MAPPING_MOCK))):
        
        result = DocumentService.map_asset_name("INVESTRARA11 CI")
        assert result == "RARA11"


def test_map_asset_name_not_found():
    """
    Testa se o nome original é mantido quando não há correspondência no De/Para.
    """
    with patch('src.services.document_service.os.path.exists', return_value=True), \
         patch('builtins.open', mock_open(read_data=json.dumps(ASSET_MAPPING_MOCK))):
        
        result = DocumentService.map_asset_name("ATIVO DESCONHECIDO")
        assert result == "ATIVO DESCONHECIDO"