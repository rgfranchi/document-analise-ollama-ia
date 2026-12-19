// web/js/file_manager.js

async function selectFolderOnly() {
    const folder = await API.selectFolder();
    if (folder) {
        document.getElementById('folder_path').value = folder;
        await API.saveJsonFile("settings", { folder_path: folder });
        loadFiles();
    }
}

async function loadFiles() {
    const folder = document.getElementById('folder_path').value;
    const template_id = document.getElementById('pdf_action_template').value;
    const tbody = document.getElementById('file_list_body');
    
    console.log("DEBUG loadFiles - Folder:", folder);
    console.log("DEBUG loadFiles - Template:", template_id);
    console.log("DEBUG loadFiles - Tbody encontrado?", tbody !== null);

    if (!folder || !template_id) {
                console.log("DEBUG loadFiles - Abortado: Faltou folder ou template.");
                return;}
    tbody.innerHTML = "<tr><td colspan='3'>Carregando...</td></tr>";
    
    const response = await API.listFiles(folder, "pdf", template_id);
    tbody.innerHTML = "";
    document.getElementById('select_all').checked = false;
    updateProcessButtonState();
    
    if (response.status === 'error') {
        tbody.innerHTML = `<tr><td colspan='3' style='color:red'>${response.message}</td></tr>`;
        return;
    }
    
    response.files.forEach((file) => {
        const tr = document.createElement('tr');
        tr.style.borderBottom = "1px solid #eee";
        const statusColor = file.processed ? 'gray' : 'green';
        const statusText = file.processed ? 'Processado' : 'Pendente';
        
        tr.innerHTML = `
            <td style="padding: 10px;"><input type="checkbox" class="file-checkbox" value="${file.name}" onchange="updateProcessButtonState()"></td>
            <td style="padding: 10px; color: ${file.processed ? '#888' : '#000'};">${file.name}</td>
            <td style="padding: 10px; color: ${statusColor}; font-weight: bold;">${statusText}</td>
        `;
        tbody.appendChild(tr);
    });
}

function toggleSelectAll() {
    const isChecked = document.getElementById('select_all').checked;
    document.querySelectorAll('.file-checkbox').forEach(cb => cb.checked = isChecked);
    updateProcessButtonState();
}

function updateProcessButtonState() {
    const checkedCount = document.querySelectorAll('.file-checkbox:checked').length;
    const btn = document.getElementById('btn_process_pdf');
    if (btn) btn.disabled = checkedCount === 0;
}

async function processSelectedFiles() {
    const checkboxes = document.querySelectorAll('.file-checkbox:checked');
    const selectedFiles = Array.from(checkboxes).map(cb => cb.value);
    
    if (selectedFiles.length === 0) return;
    
    const folder = document.getElementById('folder_path').value;
    const template_id = document.getElementById('pdf_action_template').value;
    const model = document.getElementById('ai_model').value;
    const category = "pdf";
    
    const msgDiv = document.getElementById('execution_msg');
    const container = document.getElementById('results_container');
    const btnProcess = document.getElementById('btn_process_pdf'); // Pega o botão
    
    // === TRAVA O BOTÃO ===
    btnProcess.disabled = true;
    btnProcess.innerText = "⏳ Processando...";
    
    msgDiv.innerText = `⏳ Preparando processamento...`;
    container.innerHTML = "";
    
    try {
        // 1. INJEÇÃO DOS ARQUIVOS
        const templateData = await API.getTemplate(category, template_id);
        if (!templateData || !templateData.schema_file || !templateData.output_file) {
            throw new Error("Template não possui schema_file ou output_file configurados.");
        }

        const schemaData = await API.getSchemaFile(templateData.schema_file);
        const outputData = await API.getSchemaFile(templateData.output_file);

        let promptText = "";
        if (templateData.prompt_file) {
            const promptResponse = await API.getPromptFile(templateData.prompt_file);
            if (promptResponse.status === 'success') {
                promptText = promptResponse.content;
            }
        }

        const finalTemplate = {
            ...templateData,
            prompt: promptText,
            fields_schema: schemaData,
            output_config: outputData
        };

        msgDiv.innerText = `⏳ Processando ${selectedFiles.length} arquivo(s)... Aguarde.`;
        
        // 2. CHAMA O PYTHON
        const response = await API.processSelectedFiles(folder, selectedFiles, category, finalTemplate, model);
        
        if (response.status === 'success') {
            msgDiv.innerText = `✅ ${response.message}`;
            console.log("DEBUG response.data:", response.data);
            renderDynamicBlocks(response.data, response.debug);
            loadFiles(); 
        } else {
            msgDiv.innerText = "❌ Erro";
            container.innerHTML = `<p style="color:red">${response.message}</p>`;
        }
    } catch (e) {
        msgDiv.innerText = "❌ Erro na preparação";
        container.innerHTML = `<p style="color:red">${e.message}</p>`;
    } finally {
        // === DESTRAVA O BOTÃO (SEMPRE EXECUTA) ===
        btnProcess.disabled = false;
        btnProcess.innerText = "▶️ Processar Selecionados";
    }
}

// --- PREVIEW DE PÁGINAS ---
let currentPreviewPages = [];

async function openPagePreview() {
    const selectedCheckbox = document.querySelector('.file-checkbox:checked');
    if (!selectedCheckbox) {
        alert("Selecione pelo menos um arquivo na lista primeiro.");
        return;
    }
    
    const fileName = selectedCheckbox.value;
    const folder = document.getElementById('folder_path').value;
    const template_id = document.getElementById('pdf_action_template').value;
    const category = "pdf";
    
    const response = await API.previewPages(`${folder}/${fileName}`, category, template_id);
    
    if (response.status === 'success') {
        currentPreviewPages = response.pages;
        const select = document.getElementById('pages_multiselect');
        select.innerHTML = '';
        
        response.pages.forEach(p => {
            const opt = document.createElement('option');
            opt.value = p.page;
            opt.textContent = `Página ${p.page}`;
            select.appendChild(opt);
        });
        
        document.getElementById('page_text_preview').value = "";
        document.getElementById('page_preview_modal').showModal();
    } else {
        alert("Erro ao ler PDF: " + response.message);
    }
}

function updatePreviewText() {
    const select = document.getElementById('pages_multiselect');
    const selectedOptions = Array.from(select.selectedOptions).map(opt => parseInt(opt.value));
    
    if (selectedOptions.length === 0) {
        document.getElementById('page_text_preview').value = "";
        return;
    }
    
    const lastPage = selectedOptions[selectedOptions.length - 1];
    const pageData = currentPreviewPages.find(p => p.page === lastPage);
    
    if (pageData) {
        document.getElementById('page_text_preview').value = pageData.text;
    }
}

async function saveSelectedPages() {
    const select = document.getElementById('pages_multiselect');
    const selectedOptions = Array.from(select.selectedOptions).map(opt => parseInt(opt.value));
    const template_id = document.getElementById('pdf_action_template').value;
    
    if (selectedOptions.length === 0) {
        return alert("Selecione pelo menos uma página.");
    }
    
    try {
        const response = await API.saveTemplatePages("pdf", template_id, selectedOptions);
        
        // PROTEÇÃO CONTRA NULL
        if (response && response.status === 'success') {
            alert(response.message);
            document.getElementById('page_preview_modal').close();
        } else {
            alert("Erro: " + (response ? response.message : "Resposta inválida do servidor."));
        }
    } catch (e) {
        alert("Erro de comunicação: " + e.message);
    }
}

async function clearPageNumbers() {
    const template_id = document.getElementById('pdf_action_template').value;
    if (!confirm("Tem certeza que deseja remover a seleção de páginas? O PDF inteiro será processado.")) return;
    
    const response = await API.saveTemplatePages("pdf", template_id, []);
    if (response.status === 'success') {
        alert("Seleção de páginas removida. O PDF inteiro será processado.");
        document.getElementById('page_preview_modal').close();
    } else {
        alert("Erro: " + response.message);
    }
}


async function selectDestinationFolder() {
    // O PyWebView tem um método nativo para selecionar pastas
    const folder = await window.pywebview.api.select_folder();
    if (folder) {
        document.getElementById('destination_folder').value = folder;
        // Salva a preferência no backend
        await API.saveJsonFile("settings", { destination_folder: folder });
    }
}

async function moveSelectedFiles() {
    const checkboxes = document.querySelectorAll('.file-checkbox:checked');
    const selectedFiles = Array.from(checkboxes).map(cb => cb.value);
    
    if (selectedFiles.length === 0) {
        return alert("Selecione pelo menos um arquivo para mover.");
    }

    const sourceFolder = document.getElementById('folder_path').value;
    const destFolder = document.getElementById('destination_folder').value;

    if (!destFolder) {
        return alert("Selecione a pasta de destino primeiro.");
    }

    if (!confirm(`Mover ${selectedFiles.length} arquivo(s) para ${destFolder}?`)) return;

    const msgDiv = document.getElementById('execution_msg');
    msgDiv.innerText = "⏳ Movendo arquivos...";

    try {
        const response = await API.moveFiles(sourceFolder, selectedFiles, destFolder);
        
        if (response.status === 'success') {
            msgDiv.innerText = `✅ ${response.message}`;
            loadFiles(); // Atualiza a lista (os arquivos movidos desaparecerão)
        } else {
            msgDiv.innerText = `❌ Erro: ${response.message}`;
        }
    } catch (e) {
        msgDiv.innerText = `❌ Erro: ${e.message}`;
    }
}