// web/js/json_editor.js

let jedisonInstance = null;

// --- SCHEMAS ---
const SCHEMAS = {
    asset_mapping: {
        "type": "array",
        "title": "De/Para de Ativos",
        "x-format": "table-object",
        "x-arrayMove": false, // Remove setas
        "x-sortable": false,
        "x-arrayDeleteAll": true,
        "items": {
            "type": "object",
            "properties": {
                "chave": { 
                    "type": "string", 
                    "title": "Nome do Ativo (Chave)",
                    "description": "Nome extraído do PDF" // Texto de ajuda
                },
                "valor": { 
                    "type": "string", 
                    "title": "Ticker (Valor)",
                    "description": "Código do ativo na B3"
                }
            }
        }
    },
    settings: {
        "type": "object",
        "title": "Configurações",
        "properties": {
            "folder_path": { 
                "type": "string", 
                "title": "Diretório Padrão",
                "description": "Caminho da pasta onde os arquivos são buscados.",
                "readOnly": true 
            },
            "destination_folder": { 
                "type": "string", 
                "title": "Diretório de Destino",
                "description": "Caminho da pasta para onde os arquivos são movidos.",
                "readOnly": true 
            },
            "global_format": {
                "type": "object",
                "title": "Formatação",
                "properties": {
                    "float_separator": { 
                        "type": "string", 
                        "title": "Separador Decimal",
                        "description": "Usado nos valores (vírgula ou ponto).",
                        "enum": [",", "."],
                        "x-enumTitles": ["Vírgula (,)", "Ponto (.)"]
                    }
                }
            },
            "processed_files": {
                "type": "array",
                "title": "Arquivos Processados",
                "description": "Histórico de arquivos já importados.",
                "x-format": "table-object",
                "x-arrayMove": false,
                "x-sortable": false,
                "x-arrayFooterAdd": false,
                "x-arrayDeleteAll": true,
                "x-arrayButtonsPosition": "right",
                "default": [],
                "items": {
                    "type": "object",
                    "properties": {
                        "nome": {
                            "type": "string",
                            "title": "Arquivo",
                            "readOnly": true
                        }
                    }
                }
            }
        }
    },
    templates: {
        "type": "object",
        "title": "Gerenciador de Templates",
        "properties": {
            "pdf": {
                "type": "object",
                "title": "📄 Templates PDF",
                "x-format": "fieldset", // Cria uma "caixa" visual (se o tema suportar)
                "properties": {
                    "label": { 
                        "type": "string", 
                        "title": "Rótulo da Aba",
                        "description": "Ex: Documentos PDF"
                    },
                    "templates": {
                        "type": "object",
                        "title": "Templates",
                        "additionalProperties": {
                            "type": "object",
                            "title": "Template",
                            "properties": {
                                "name": { "type": "string", "title": "Nome do Template" },
                                "file_regex": { "type": "string", "title": "Regex de Busca" },
                                "pdf_password": { "type": "string", "title": "Senha" },
                                "prompt_file": { 
                                    "type": "string", 
                                    "title": "Arquivo de Prompt (.md)",
                                    "description": "Selecione o arquivo MD que será lido pela IA."
                                    // O enum será injetado via JavaScript
                                },
                                "schema_file": {
                                    "type": "string",
                                    "title": "Arquivo de Schema (.json)",
                                    "description": "Nome do arquivo (ex: nota_schema.json)"
                                },
                                "output_file": {
                                    "type": "string",
                                    "title": "Arquivo de Output (.json)",
                                    "description": "Nome do arquivo (ex: nota_output.json)"
                                }
                            }
                        }
                    }
                }
            },
            "texto": {
                "type": "object",
                "title": "📝 Templates Texto Livre",
                "x-format": "fieldset",
                "properties": {
                    "label": { 
                        "type": "string", 
                        "title": "Rótulo da Aba",
                        "description": "Ex: Texto Livre"
                    },
                    "templates": {
                        "type": "object",
                        "title": "Templates",
                        "additionalProperties": {
                            "type": "object",
                            "title": "Template",
                            "properties": {
                                "name": { "type": "string", "title": "Nome do Template" },
                                "prompt_file": { 
                                    "type": "string", 
                                    "title": "Arquivo de Prompt (.md)",
                                    "description": "Selecione o arquivo MD que será lido pela IA."
                                    // O enum será injetado via JavaScript
                                },
                                "schema_file": {
                                    "type": "string",
                                    "title": "Arquivo de Schema (.json)",
                                    "description": "Nome do arquivo (ex: nota_schema.json)"
                                },
                                "output_file": {
                                    "type": "string",
                                    "title": "Arquivo de Output (.json)",
                                    "description": "Nome do arquivo (ex: nota_output.json)"
                                }
                            }
                        }
                    }
                }
            }
        }
    }
};

// --- CONVERSORES ---
function objectToArray(obj) {
    if (!obj) return [];
    return Object.entries(obj).map(([chave, valor]) => ({ chave, valor }));
}

function arrayToObject(arr) {
    const obj = {};
    if (!arr) return obj;
    arr.forEach(item => {
        if (item.chave) obj[item.chave] = item.valor;
    });
    return obj;
}

// --- LÓGICA DO EDITOR ---

// function initJsonEditor() {
//         console.log("--- INICIANDO TEMPLATE EDITOR (JEDISON) ---");
//     const container = document.getElementById('jedison_container');
    
//     // Se o container não existe no DOM, aborta
//     if (!container) {
//         console.warn("Container do Jedison não encontrado.");
//         return;
//     }
    
//     // Se já foi inicializado, não faz nada
//     if (jedisonInstance) return; 
    
//     loadSelectedJsonFile();
// }

// =========================================
// DATA MAPPER: CONVERSÃO DE/ PARA O SERVIDOR
// =========================================

function fromServer(filename, data) {
    // Transforma o dado que veio do disco para o formato que o Jedison espera
    let parsedData = JSON.parse(JSON.stringify(data)); // Cópia profunda

    if (filename === 'asset_mapping') {
        if (parsedData && !Array.isArray(parsedData)) {
            parsedData = Object.entries(parsedData).map(([chave, valor]) => ({ chave, valor }));
        }
    }

    if (filename === 'settings') {
        if (parsedData.processed_files && Array.isArray(parsedData.processed_files)) {
            parsedData.processed_files = parsedData.processed_files.map(f => 
                typeof f === 'string' ? { nome: f } : f
            );
        }
    }

    return parsedData;
}

function toServer(filename, data) {
    // Transforma o dado do Jedison de volta para o formato do disco
    let parsedData = JSON.parse(JSON.stringify(data)); // Cópia profunda

    if (filename === 'asset_mapping') {
        if (Array.isArray(parsedData)) {
            const obj = {};
            parsedData.forEach(item => {
                if (item.chave) obj[item.chave] = item.valor;
            });
            parsedData = obj;
        }
    }

    if (filename === 'settings') {
        if (parsedData.processed_files && Array.isArray(parsedData.processed_files)) {
            parsedData.processed_files = parsedData.processed_files.map(item => item.nome);
        }
    }

    return parsedData;
}

async function loadSelectedJsonFile() {
    const filename = document.getElementById('json_file_selector').value;
    const statusDiv = document.getElementById('editor_status');
    const container = document.getElementById('jedison_container');
    
    if (!container) return;

    statusDiv.innerText = `Carregando ${filename}.json...`;
    statusDiv.style.color = "blue";

    try {
        container.innerHTML = '';
        if (jedisonInstance) { jedisonInstance.destroy(); jedisonInstance = null; }

        let data = await API.getJsonFile(filename);
        let currentSchema = JSON.parse(JSON.stringify(SCHEMAS[filename]));

        // === USA O FROM SERVER ===
        data = fromServer(filename, data);

        // === INJEÇÃO DE LISTAS (PROMPTS E SCHEMAS) ===
        if (filename === 'templates') {
            const promptFiles = await API.getPromptFiles();
            const schemaFiles = await API.listSchemaFiles();

            const schemasOnly = schemaFiles.filter(f => f.includes('_schema'));
            const outputsOnly = schemaFiles.filter(f => f.includes('_output'));

            const injectEnums = (templateObj) => {
                if (templateObj.prompt_file) templateObj.prompt_file.enum = promptFiles;
                if (templateObj.schema_file) templateObj.schema_file.enum = schemasOnly;
                if (templateObj.output_file) templateObj.output_file.enum = outputsOnly;
            };

            if (currentSchema.properties.pdf) injectEnums(currentSchema.properties.pdf.properties.templates.additionalProperties.properties);
            if (currentSchema.properties.texto) injectEnums(currentSchema.properties.texto.properties.templates.additionalProperties.properties);
        }

        jedisonInstance = new Jedison.Create({
            container: container,
            theme: new Jedison.ThemeTailwind4(),
            schema: currentSchema,
            validation: false,
            btnContents: false,
            btnIcons: true,
            iconLib: 'fontawesome6',
            enableCollapseToggle: true
        });
        
        jedisonInstance.setValue(data);
        
        statusDiv.innerText = `${filename}.json carregado.`;
        statusDiv.style.color = "green";
        
    } catch (e) {
        statusDiv.innerText = "Erro ao carregar: " + e.message;
        statusDiv.style.color = "red";
    }
}

async function openPromptEditor() {
    // Busca a lista de arquivos .md na pasta prompts/
    const promptFiles = await API.listPromptFiles(); // Nova API
    
    // Pega o template selecionado na aba PDF para saber qual prompt editar por padrão
    const template_id = document.getElementById('pdf_action_template').value;
    const templateData = await API.getTemplate("pdf", template_id);
    
    const select = document.getElementById('prompt_file_selector');
    select.innerHTML = '<option value="">Selecione um prompt...</option>';
    
    promptFiles.forEach(f => {
        const opt = document.createElement('option');
        opt.value = f;
        opt.textContent = f;
        select.appendChild(opt);
    });
    
    // Se o template tiver um prompt_file, já o seleciona
    if (templateData && templateData.prompt_file) {
        select.value = templateData.prompt_file;
    }

    // Abre o modal
    document.getElementById('prompt_editor_modal').showModal();
    
    // Carrega o conteúdo do arquivo selecionado
    if (select.value) {
        loadPromptFile(select.value);
    }
}

async function loadPromptFile(filename) {
    if (!filename) return;
    const statusDiv = document.getElementById('prompt_status');
    const textarea = document.getElementById('prompt_md_textarea');
    
    statusDiv.innerText = `Carregando ${filename}...`;
    statusDiv.style.color = "blue";
    
    try {
        const response = await API.getPromptMd(filename);
        if (response.status === 'success') {
            textarea.value = response.content;
            statusDiv.innerText = `${filename} carregado.`;
            statusDiv.style.color = "green";
        } else {
            textarea.value = "";
            statusDiv.innerText = response.message;
            statusDiv.style.color = "red";
        }
    } catch (e) {
        statusDiv.innerText = "Erro: " + e.message;
        statusDiv.style.color = "red";
    }
}

async function savePromptMd() {
    const filename = document.getElementById('prompt_file_selector').value;
    const content = document.getElementById('prompt_md_textarea').value;
    
    if (!filename) return alert("Selecione um arquivo.");
    
    const statusDiv = document.getElementById('prompt_status');
    statusDiv.innerText = "Salvando...";
    statusDiv.style.color = "blue";
    
    const response = await API.savePromptMd(filename, content);
    if (response.status === 'success') {
        statusDiv.innerText = response.message;
        statusDiv.style.color = "green";
    } else {
        statusDiv.innerText = "Erro: " + response.message;
        statusDiv.style.color = "red";
    }
}

async function createNewPromptFile() {
    const filename = prompt("Nome do novo arquivo (ex: novo_prompt.md):");
    if (!filename || !filename.endsWith('.md')) return alert("O arquivo precisa terminar com .md");
    
    try {
        await API.savePromptMd(filename, ""); // Cria vazio
        await openPromptEditor(); // Recarrega a lista
        document.getElementById('prompt_file_selector').value = filename;
        loadPromptFile(filename);
    } catch (e) {
        alert(e.message);
    }
}


// Variável para guardar qual arquivo está sendo editado no momento
let currentVisualFile = "templates";

async function initJsonEditor(filename) {
    if (filename) currentVisualFile = filename;
    
    const container = document.getElementById('jedison_container');
    if (!container) return;
    
    // Se o Jedison já existe, só troca o valor
    if (!jedisonInstance) {
        // Se não existe, carrega o arquivo
        await loadVisualFile(currentVisualFile);
    } else {
        await loadVisualFile(currentVisualFile);
    }
}

async function loadVisualFile(filename) {
    const statusDiv = document.getElementById('editor_status');
    const container = document.getElementById('jedison_container');
    
    if (!container) return;

    statusDiv.innerText = `Carregando ${filename}.json...`;
    statusDiv.style.color = "blue";

    try {
        container.innerHTML = '';
        if (jedisonInstance) { jedisonInstance.destroy(); jedisonInstance = null; }

        // Busca os dados do arquivo
        let data = await API.getJsonFile(filename);
        
        // --- VALIDAÇÃO: Se o arquivo não existir ou vier vazio ---
        if (data === null || data === undefined) {
            data = {};
        }

        let currentSchema = JSON.parse(JSON.stringify(SCHEMAS[filename]));

        // Conversões
        if (currentSchema.type === 'array' && data && !Array.isArray(data)) {
            data = Object.entries(data).map(([chave, valor]) => ({ chave, valor }));
        }
        if (filename === 'settings' && data.processed_files) {
            data.processed_files = data.processed_files.map(f => typeof f === 'string' ? { nome: f } : f);
        }

        // Injeção de Enums (templates)
        if (filename === 'templates') {
            const promptFiles = await API.listPromptFiles();
            const schemaFiles = await API.listSchemaFiles();

            const schemasOnly = schemaFiles.filter(f => f.includes('_schema'));
            const outputsOnly = schemaFiles.filter(f => f.includes('_output'));

            const injectEnums = (templateObj) => {
                if (templateObj.prompt_file) templateObj.prompt_file.enum = promptFiles;
                if (templateObj.schema_file) templateObj.schema_file.enum = schemasOnly;
                if (templateObj.output_file) templateObj.output_file.enum = outputsOnly;
            };

            if (currentSchema.properties.pdf) injectEnums(currentSchema.properties.pdf.properties.templates.additionalProperties.properties);
            if (currentSchema.properties.texto) injectEnums(currentSchema.properties.texto.properties.templates.additionalProperties.properties);
        }

        jedisonInstance = new Jedison.Create({
            container: container,
            theme: new Jedison.ThemeTailwind4(),
            schema: currentSchema,
            validation: false,
            btnContents: false,
            btnIcons: true,
            iconLib: 'fontawesome6',
            enableCollapseToggle: true
        });
        
        jedisonInstance.setValue(data);
        
        statusDiv.innerText = `${filename}.json carregado.`;
        statusDiv.style.color = "green";
        
    } catch (e) {
        statusDiv.innerText = "Erro ao carregar: " + e.message;
        statusDiv.style.color = "red";
    }
}

async function saveCurrentJsonFile() {
    if (!jedisonInstance) return;
    const filename = currentVisualFile; // Usa a variável global
    const statusDiv = document.getElementById('editor_status');
    
    try {
        let updatedData = jedisonInstance.getValue();
        const currentSchema = SCHEMAS[filename];
        
        if (currentSchema.type === 'array' && Array.isArray(updatedData)) {
            const obj = {};
            updatedData.forEach(item => {
                if (item.chave) obj[item.chave] = item.valor;
            });
            updatedData = obj;
        }

        if (filename === 'settings' && updatedData.processed_files) {
            updatedData.processed_files = updatedData.processed_files.map(item => item.nome);
        }
        
        const result = await API.saveJsonFile(filename, updatedData);
        
        if (result.status === 'success') {
            statusDiv.innerText = "✅ " + result.message;
            statusDiv.style.color = "green";
        } else {
            statusDiv.innerText = "❌ Erro: " + result.message;
            statusDiv.style.color = "red";
        }
    } catch (e) {
        statusDiv.innerText = "❌ Erro: " + e.message;
        statusDiv.style.color = "red";
    }
}




// async function openPromptEditor() {
//     // Pega o template selecionado na aba de PDFs
//     const templateSelect = document.getElementById('pdf_action_template');
//     if (!templateSelect || !templateSelect.value) {
//         alert("Selecione um template na aba de PDFs primeiro.");
//         return;
//     }
    
//     const template_id = templateSelect.value;
//     const category = "pdf"; 
    
//     const response = await API.getPromptMd(category, template_id);
//     if (response.status === 'success') {
//         document.getElementById('prompt_md_textarea').value = response.content;
//         document.getElementById('prompt_editor_modal').showModal();
//     } else {
//         alert("Erro: " + response.message);
//     }
// }

// async function savePromptMd() {
//     const templateSelect = document.getElementById('pdf_action_template');
//     const template_id = templateSelect.value;
//     const category = "pdf";
//     const content = document.getElementById('prompt_md_textarea').value;
    
//     const response = await API.savePromptMd(category, template_id, content);
//     if (response.status === 'success') {
//         alert(response.message);
//         document.getElementById('prompt_editor_modal').close();
//     } else {
//         alert("Erro: " + response.message);
//     }
// }