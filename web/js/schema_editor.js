// web/js/schema_editor.js

let legacySchemaEditor = null;
let currentEditingFile = { type: null, filename: null };

async function initSchemaEditor() {
    console.log("--- INICIANDO SCHEMA EDITOR ---");

    const schemaSelect = document.getElementById('schema_file_selector');
    const outputSelect = document.getElementById('output_file_selector');
    
    // Se os elementos não existem, o componente ainda não foi carregado
    if (!schemaSelect || !outputSelect) {
        console.warn("Selects de schema não encontrados no DOM ainda.");
        return; 
    }

    try {
        const files = await API.listSchemaFiles();
        console.log("--- FILES ---", files);
        // Limpa as opções para recarregar do zero
        schemaSelect.innerHTML = '<option value="">Selecione um Schema...</option>';
        outputSelect.innerHTML = '<option value="">Selecione um Output...</option>';

        files.forEach(f => {
            if (f.includes('_schema')) {
                const opt = document.createElement('option');
                opt.value = f;
                opt.textContent = f.replace('_schema.json', '').toUpperCase();
                schemaSelect.appendChild(opt);
            } else if (f.includes('_output')) {
                const opt = document.createElement('option');
                opt.value = f;
                opt.textContent = f.replace('_output.json', '').toUpperCase();
                outputSelect.appendChild(opt);
            }
        });
        
        // Se houver arquivos, carrega o primeiro schema por padrão
        if (schemaSelect.options.length > 1) {
            schemaSelect.selectedIndex = 1;
            loadSelectedSchemaFile('schema');
        } else if (outputSelect.options.length > 1) {
            outputSelect.selectedIndex = 1;
            loadSelectedSchemaFile('output');
        }
        
    } catch (e) {
        console.error("Erro ao carregar lista de schemas:", e);
    }
}

async function loadSelectedSchemaFile(type) {
    const schemaSelect = document.getElementById('schema_file_selector');
    const outputSelect = document.getElementById('output_file_selector');
    
    // CORREÇÃO: Busca o status do painel de código (code_status), que é o ID atual no HTML
    const statusDiv = document.getElementById('code_status'); 
    
    let filename = "";
    if (type === 'schema') { filename = schemaSelect.value; outputSelect.value = ""; } 
    else { filename = outputSelect.value; schemaSelect.value = ""; }

    if (!filename) {
        if(legacySchemaEditor) { legacySchemaEditor.destroy(); legacySchemaEditor = null; }
        const container = document.getElementById('jsoneditor_container');
        if (container) container.innerHTML = '';
        return;
    }

    // PROTEÇÃO: Se o statusDiv não existir, não tenta escrever (evita o erro)
    if (statusDiv) {
        statusDiv.innerText = `Carregando ${filename}...`;
        statusDiv.style.color = "blue";
    }

    try {
        if (legacySchemaEditor) legacySchemaEditor.destroy();
        const container = document.getElementById('jsoneditor_container');
        if (!container) return;

        container.innerHTML = '';

        currentEditingFile = { type: type, filename: filename };
        const data = await API.getSchemaFile(filename);

        const options = { mode: 'tree', modes: ['tree', 'code'] };
        legacySchemaEditor = new JSONEditor(container, options);
        legacySchemaEditor.set(data);

        if (statusDiv) {
            statusDiv.innerText = `${filename} carregado.`;
            statusDiv.style.color = "green";
        }
    } catch (e) {
        if (statusDiv) {
            statusDiv.innerText = "Erro: " + e.message;
            statusDiv.style.color = "red";
        }
    }
}

async function saveSelectedSchemaFile() {
    // Pega o status correto do novo layout
    const statusDiv = document.getElementById('code_status'); 
    
    if (!legacySchemaEditor || !currentEditingFile || !currentEditingFile.filename) {
        return alert("Nenhum arquivo aberto para salvar.");
    }

    try {
        const updatedData = legacySchemaEditor.get();
        
        if (updatedData === null || updatedData === undefined) {
            throw new Error("O JSON está vazio ou inválido.");
        }

        const result = await API.saveSchemaFile(currentEditingFile.filename, updatedData);
        
        if (statusDiv) {
            if (result.status === 'success') {
                statusDiv.innerText = "✅ " + result.message;
                statusDiv.style.color = "green";
            } else {
                statusDiv.innerText = "❌ Erro: " + result.message;
                statusDiv.style.color = "red";
            }
        }
    } catch (e) {
        if (statusDiv) {
            statusDiv.innerText = "❌ Erro: Verifique a sintaxe do JSON. " + e.message;
            statusDiv.style.color = "red";
        } else {
            alert("Erro: " + e.message);
        }
    }
}

async function createNewSchemaFile() {
    const filename = prompt("Nome do novo arquivo (ex: novo_schema.json ou novo_output.json):");
    
    if (!filename || !filename.endsWith('.json')) {
        return alert("O arquivo precisa terminar com .json");
    }

    try {
        // Cria o arquivo vazio no disco
        const result = await API.saveSchemaFile(filename, {});
        
        if (result.status === 'success') {
            // Recarrega a lista de arquivos nos selects
            await initSchemaEditor();
            
            // Define o tipo (schema ou output) baseado no nome
            const type = filename.includes('_output') ? 'output' : 'schema';
            
            // Pega o select correspondente
            const selectId = type === 'schema' ? 'schema_file_selector' : 'output_file_selector';
            const select = document.getElementById(selectId);
            
            // Seleciona o novo arquivo no dropdown
            select.value = filename;
            
            // Carrega o arquivo (que estará vazio) no editor
            loadSelectedSchemaFile(type);
            
            document.getElementById('schema_status').innerText = `✅ ${filename} criado com sucesso!`;
            document.getElementById('schema_status').style.color = "green";
        } else {
            alert("Erro ao criar: " + result.message);
        }
    } catch (e) {
        alert("Erro ao criar arquivo: " + e.message);
    }
}

async function deleteCurrentSchemaFile() {
    if (!currentEditingFile.filename) return alert("Nenhum arquivo selecionado.");
    if (!confirm(`Excluir ${currentEditingFile.filename}?`)) return;
    try {
        await API.deleteSchemaFile(currentEditingFile.filename);
        if (legacySchemaEditor) { legacySchemaEditor.destroy(); legacySchemaEditor = null; }
        document.getElementById('jsoneditor_container').innerHTML = '';
        currentEditingFile = { type: null, filename: null };
        await initSchemaEditor();
    } catch (e) { alert(e.message); }
}

async function reloadCurrentSchemaFile() {
    if (!currentEditingFile || !currentEditingFile.filename) {
        alert("Nenhum arquivo aberto para recarregar.");
        return;
    }
    
    // Chama a função de carregar novamente com os dados atuais
    await loadSelectedSchemaFile(currentEditingFile.type);
}