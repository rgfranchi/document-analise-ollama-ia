let jsonEditorInstance = null;

window.addEventListener('pywebviewready', async () => {
    try {
        const config = await window.pywebview.api.get_initial_config();

        // Preenche inputs
        document.getElementById('folder_path').value = config.folder_path || '';
        
        const templates = config.templates;

        // Popula Dropdowns da Aba PDF
        if (templates.pdf) {
            const selectPdf = document.getElementById('pdf_action_template');
            selectPdf.innerHTML = '';
            templates.pdf.templates.forEach(t => {
                const opt = document.createElement('option');
                opt.value = t.id;
                opt.textContent = t.name;
                selectPdf.appendChild(opt);
            });
        }

        // Popula Dropdowns da Aba Texto Livre
        if (templates.texto) {
            const selectTexto = document.getElementById('text_action_template');
            selectTexto.innerHTML = '';
            templates.texto.templates.forEach(t => {
                const opt = document.createElement('option');
                opt.value = t.id;
                opt.textContent = t.name;
                selectTexto.appendChild(opt);
            });
        }

        // Inicializa o Editor se a aba de configurações estiver ativa
        if (document.getElementById('tab-config').classList.contains('active')) {
            initJsonEditor();
        }
    } catch (e) {
        console.error("Erro ao carregar inicial:", e);
    }
});

function switchTab(tabId) {
    document.querySelectorAll('.tab-btn').forEach(btn => btn.classList.remove('active'));
    document.querySelectorAll('.tab-content').forEach(content => content.classList.remove('active'));
    document.querySelector(`.tab-btn[onclick="switchTab('${tabId}')"]`).classList.add('active');
    document.getElementById(tabId).classList.add('active');
    
    if (tabId === 'tab-config') initJsonEditor();
}

async function selectFolderOnly() {
    const folder = await window.pywebview.api.select_folder();
    if (folder) {
        document.getElementById('folder_path').value = folder;
        loadFiles();
    }
}

async function loadFiles() {
    const folder = document.getElementById('folder_path').value;
    const template_id = document.getElementById('pdf_action_template').value;
    const tbody = document.getElementById('file_list_body');
    
    if (!folder) return;
    tbody.innerHTML = "<tr><td colspan='3'>Carregando...</td></tr>";
    
    const response = await window.pywebview.api.list_files(folder, "pdf", template_id);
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
    document.getElementById('btn_process_pdf').disabled = checkedCount === 0;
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
    
    msgDiv.innerText = `⏳ Processando ${selectedFiles.length} arquivo(s)... Aguarde.`;
    container.innerHTML = "";
    
    const response = await window.pywebview.api.process_selected_files(folder, selectedFiles, category, template_id, model);
    
    if (response.status === 'success') {
        msgDiv.innerText = `✅ ${response.message}`;
        renderDynamicBlocks(response.data);
        loadFiles(); 
    } else {
        msgDiv.innerText = "❌ Erro";
        container.innerHTML = `<p style="color:red">${response.message}</p>`;
    }
}

async function processRawText() {
    const text = document.getElementById('raw_text').value;
    const template_id = document.getElementById('text_action_template').value;
    const model = document.getElementById('ai_model').value;
    const msgDiv = document.getElementById('execution_msg');
    const container = document.getElementById('results_container');

    if (!text.trim()) {
        msgDiv.innerText = "⚠️ Cole algum texto primeiro.";
        return;
    }
    msgDiv.innerText = "⏳ Processando texto...";
    container.innerHTML = "";
    
    // AQUI ESTAVA O ERRO: mudar de process_text para process_raw_text
    const response = await window.pywebview.api.process_raw_text(text, "texto", template_id, model);
    
    if (response.status === 'success') {
        msgDiv.innerText = `✅ ${response.message}`;
        renderDynamicBlocks(response.data);
    } else {
        msgDiv.innerText = "❌ Erro";
        container.innerHTML = `<p style="color:red">${response.message}</p>`;
    }
}

function renderDynamicBlocks(dataObj) {
    const container = document.getElementById('results_container');
    container.innerHTML = "";
    
    if (!dataObj || Object.keys(dataObj).length === 0) {
        container.innerHTML = "<p>Nenhuma transação encontrada.</p>";
        return;
    }

    for (const [group, conteudo] of Object.entries(dataObj)) {
        const block = document.createElement('div');
        block.className = 'broker-block';
        const uniqueId = group.replace(/\s+/g, '_');
        
        block.innerHTML = `
            <div class="broker-header">
                <h3 class="broker-title">${group}</h3>
                <button class="btn-copy-small" onclick="copyBlock('${uniqueId}', this)">📋 Copiar</button>
            </div>
            <textarea id="ta_${uniqueId}" class="broker-textarea" readonly>${conteudo}</textarea>
        `;
        container.appendChild(block);
    }
    toggleHeaders();
}

function copyBlock(uniqueId, btn) {
    const textarea = document.getElementById(`ta_${uniqueId}`);
    if (!textarea) return;
    
    const textToCopy = textarea.value;
    
    navigator.clipboard.writeText(textToCopy).then(() => {
        const originalText = btn.innerText;
        btn.innerText = "✅ Copiado!";
        setTimeout(() => { btn.innerText = originalText; }, 2000);
    });
}

// --- LÓGICA DO EDITOR JSON ---
async function initJsonEditor() {
    if (jsonEditorInstance) return;

    const container = document.getElementById('jsoneditor_container');
    if (!container || typeof JSONEditor === 'undefined') return;

    try {
        const options = { mode: 'tree', modes: ['tree', 'code'] };
        jsonEditorInstance = new JSONEditor(container, options);
        await loadSelectedJsonFile();
    } catch (e) {
        console.error("Erro ao inicializar JSONEditor:", e);
    }
}

async function loadSelectedJsonFile() {
    if (!jsonEditorInstance) return;
    
    const filename = document.getElementById('json_file_selector').value;
    const statusDiv = document.getElementById('editor_status');
    
    try {
        statusDiv.innerText = `Carregando ${filename}.json...`;
        statusDiv.style.color = "blue";
        
        const data = await window.pywebview.api.get_json_file(filename);
        jsonEditorInstance.set(data);
        
        statusDiv.innerText = `${filename}.json carregado.`;
        statusDiv.style.color = "green";
    } catch (e) {
        statusDiv.innerText = "Erro ao carregar: " + e;
        statusDiv.style.color = "red";
    }
}

async function saveCurrentJsonFile() {
    if (!jsonEditorInstance) return;
    
    const filename = document.getElementById('json_file_selector').value;
    const statusDiv = document.getElementById('editor_status');
    
    try {
        const updatedJson = jsonEditorInstance.get();
        const result = await window.pywebview.api.save_json_file(filename, updatedJson);
        
        if (result.status === 'success') {
            statusDiv.innerText = "✅ " + result.message;
            statusDiv.style.color = "green";
            
            if (filename === 'templates') {
                setTimeout(() => location.reload(), 1000);
            }
        } else {
            statusDiv.innerText = "❌ Erro: " + result.message;
            statusDiv.style.color = "red";
        }
    } catch (e) {
        statusDiv.innerText = "❌ Erro de comunicação: " + e;
        statusDiv.style.color = "red";
    }
}

// Adicione esta função no final do arquivo
function toggleHeaders() {
    const includeHeader = document.getElementById('include_header').checked;
    const textareas = document.querySelectorAll('.broker-textarea');
    
    textareas.forEach(ta => {
        // Salva o texto original na primeira vez que a função roda
        if (!ta.dataset.fullText) {
            ta.dataset.fullText = ta.value;
        }
        
        const fullText = ta.dataset.fullText;
        
        if (includeHeader) {
            ta.value = fullText;
        } else {
            // Remove as duas primeiras linhas (cabeçalho e traços)
            const lines = fullText.split('\n');
            // Pula as 2 primeiras linhas
            ta.value = lines.slice(2).join('\n').trim();
        }
    });
}

let currentPreviewPages = []; // Variável global temporária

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
    
    // Precisamos da senha. Vamos buscar do template via API
    // Mas como o python já tem, podemos apenas pedir para ele ler o arquivo.
    // A função preview_pages já lida com a senha.
    
    const response = await window.pywebview.api.preview_pages(`${folder}/${fileName}`, category, template_id);
    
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
        
        // Pré-seleciona as páginas que já estão no template (se houver)
        // (Opcional: precisaríamos de uma API para ler as páginas salvas, mas por hora deixamos vazio)
        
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
    
    // Pega o texto da última página selecionada para visualização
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
        alert("Selecione pelo menos uma página.");
        return;
    }
    
    const response = await window.pywebview.api.save_template_pages("pdf", template_id, selectedOptions);
    
    if (response.status === 'success') {
        alert(response.message);
        document.getElementById('page_preview_modal').close();
    } else {
        alert("Erro: " + response.message);
    }
}

async function openPromptEditor() {
    const template_id = document.getElementById('pdf_action_template').value;
    if (!template_id) return alert("Selecione um template primeiro.");
    
    // Pega a categoria ("pdf")
    const category = "pdf"; 
    
    const response = await window.pywebview.api.get_prompt_md(category, template_id);
    if (response.status === 'success') {
        document.getElementById('prompt_md_textarea').value = response.content;
        document.getElementById('prompt_editor_modal').showModal();
    } else {
        alert("Erro: " + response.message);
    }
}

async function savePromptMd() {
    const template_id = document.getElementById('pdf_action_template').value;
    const category = "pdf";
    const content = document.getElementById('prompt_md_textarea').value;
    
    const response = await window.pywebview.api.save_prompt_md(category, template_id, content);
    if (response.status === 'success') {
        alert(response.message);
        document.getElementById('prompt_editor_modal').close();
    } else {
        alert("Erro: " + response.message);
    }
}

async function clearPageNumbers() {
    const template_id = document.getElementById('pdf_action_template').value;
    
    if (!confirm("Tem certeza que deseja remover a seleção de páginas? O PDF inteiro será processado.")) {
        return;
    }
    
    // Chama a API passando uma lista vazia
    const response = await window.pywebview.api.save_template_pages("pdf", template_id, []);
    
    if (response.status === 'success') {
        alert("Seleção de páginas removida. O PDF inteiro será processado.");
        document.getElementById('page_preview_modal').close();
    } else {
        alert("Erro: " + response.message);
    }
}