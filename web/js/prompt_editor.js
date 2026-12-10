// web/js/prompt_editor.js

let currentPromptFile = null;

async function initPromptEditor() {
    const select = document.getElementById('prompt_file_selector');
    const statusDiv = document.getElementById('code_status');
    
    if (!select) return;
    if (statusDiv) { statusDiv.innerText = "Carregando lista de prompts..."; statusDiv.style.color = "blue"; }

    try {
        const files = await API.listPromptFiles();
        select.innerHTML = '<option value="">Selecione um prompt...</option>';
        
        files.forEach(f => {
            const opt = document.createElement('option');
            opt.value = f;
            opt.textContent = f;
            select.appendChild(opt);
        });

        if (statusDiv) { statusDiv.innerText = `${files.length} prompts encontrados.`; statusDiv.style.color = "green"; }
        
        const textarea = document.getElementById('prompt_md_textarea');
        if (textarea) textarea.value = "";
    } catch (e) {
        if (statusDiv) { statusDiv.innerText = "Erro: " + e.message; statusDiv.style.color = "red"; }
    }
}

async function loadPromptFile(filename) {
    const statusDiv = document.getElementById('code_status');
    const textarea = document.getElementById('prompt_md_textarea');
    
    if (!filename) {
        if (textarea) textarea.value = "";
        return;
    }
    if (statusDiv) { statusDiv.innerText = `Carregando ${filename}...`; statusDiv.style.color = "blue"; }
    
    try {
        const response = await API.getPromptFile(filename);
        if (response.status === 'success') {
            if (textarea) textarea.value = response.content;
            currentPromptFile = filename;
            if (statusDiv) { statusDiv.innerText = `${filename} carregado.`; statusDiv.style.color = "green"; }
        } else {
            if (textarea) textarea.value = "";
            if (statusDiv) { statusDiv.innerText = response.message; statusDiv.style.color = "red"; }
        }
    } catch (e) {
        if (statusDiv) { statusDiv.innerText = "Erro: " + e.message; statusDiv.style.color = "red"; }
    }
}

async function savePromptFile() {
    const select = document.getElementById('prompt_file_selector');
    const textarea = document.getElementById('prompt_md_textarea');
    const statusDiv = document.getElementById('code_status');
    
    if (!select || !select.value) return alert("Selecione um arquivo para salvar.");
    const filename = select.value;
    const content = textarea ? textarea.value : "";

    if (statusDiv) { statusDiv.innerText = "Salvando..."; statusDiv.style.color = "blue"; }

    try {
        const response = await API.savePromptFile(filename, content);
        if (response.status === 'success') {
            if (statusDiv) { statusDiv.innerText = "✅ " + response.message; statusDiv.style.color = "green"; }
        } else {
            if (statusDiv) { statusDiv.innerText = "❌ Erro: " + response.message; statusDiv.style.color = "red"; }
        }
    } catch (e) {
        if (statusDiv) { statusDiv.innerText = "❌ Erro: " + e.message; statusDiv.style.color = "red"; }
    }
}

async function createNewPromptFile() {
    const filename = prompt("Nome do novo arquivo (ex: novo_prompt.md):");
    if (!filename || !filename.endsWith('.md')) return alert("O arquivo precisa terminar com .md");
    
    try {
        await API.savePromptFile(filename, ""); // Cria o arquivo vazio
        await initPromptEditor(); // Recarrega a lista
        
        const select = document.getElementById('prompt_file_selector');
        if (select) {
            select.value = filename;
            loadPromptFile(filename);
        }
    } catch (e) { alert("Erro ao criar arquivo: " + e.message); }
}

async function deleteCurrentPromptFile() {
    const select = document.getElementById('prompt_file_selector');
    if (!select || !select.value) return alert("Selecione um arquivo para excluir.");
    const filename = select.value;
    if (!confirm(`Tem certeza que deseja excluir ${filename}?`)) return;

    try {
        const response = await API.deletePromptFile(filename);
        if (response.status === 'success') {
            alert("Arquivo excluído!");
            const textarea = document.getElementById('prompt_md_textarea');
            if (textarea) textarea.value = "";
            await initPromptEditor();
        } else { alert("Erro: " + response.message); }
    } catch (e) { alert("Erro ao excluir: " + e.message); }
}

async function reloadCurrentPromptFile() {
    const select = document.getElementById('prompt_file_selector');
    if (select && select.value) {
        await loadPromptFile(select.value);
    } else {
        alert("Nenhum arquivo de prompt selecionado.");
    }
}