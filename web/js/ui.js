// js/ui.js

async function loadComponent(componentName, containerId) {
    try {
        const response = await fetch(`components/${componentName}.html`);
        if (!response.ok) throw new Error(`Erro ao carregar ${componentName}`);
        const html = await response.text();
        document.getElementById(containerId).insertAdjacentHTML('beforeend', html);
    } catch (error) {
        console.error("Erro no carregamento do componente:", error);
    }
}

async function initLayout() {
    await loadComponent('tab-text', 'tabs-container');
    await loadComponent('tab-pdf', 'tabs-container');
    await loadComponent('tab-config', 'tabs-container');
    
    await loadComponent('modals', 'modals-container');
    await loadComponent('results', 'tabs-container'); 
    
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.addEventListener('click', (e) => {
            const tabId = e.target.getAttribute('data-tab');
            switchTab(tabId);
        });
    });

    switchTab('tab-text');
}

function switchTab(tabId) {
    document.querySelectorAll('.tab-btn').forEach(btn => btn.classList.remove('active'));
    document.querySelectorAll('.tab-content').forEach(content => content.classList.remove('active'));
    
    document.querySelector(`.tab-btn[data-tab="${tabId}"]`).classList.add('active');
    const tabContent = document.getElementById(tabId);
    if (tabContent) tabContent.classList.add('active');

    if (tabId === 'tab-config') {
        // Inicializa o menu lateral apenas quando entra na aba
        setTimeout(() => {
            const menu = document.querySelector('.config-menu-item');
            if (menu) loadConfigPanel('visual-templates', menu);
        }, 100);
    }
}

function loadConfigPanel(panelName, btnElement) {
    // Atualiza o visual do menu
    document.querySelectorAll('.config-menu-item').forEach(btn => btn.classList.remove('active'));
    if (btnElement) btnElement.classList.add('active');

    // Esconde todos os painéis
    const panelVisual = document.getElementById('panel-visual');
    const panelCode = document.getElementById('panel-code');
    if (panelVisual) panelVisual.style.display = 'none';
    if (panelCode) panelCode.style.display = 'none';

    if (panelName.startsWith('visual-')) {
        if (panelVisual) panelVisual.style.display = 'block';
        const title = document.getElementById('visual-panel-title');
        if (title && btnElement) title.innerText = btnElement.innerText;
        
        let filename = "templates";
        if (panelName === 'visual-settings') filename = 'settings';
        if (panelName === 'visual-assets') filename = 'asset_mapping';
        
        setTimeout(() => {
            // Chama a função que está no template_editor.js
            if (typeof initJsonEditor === 'function') {
                initJsonEditor(filename);
            }
        }, 50);
    }
    
    if (panelName.startsWith('code-')) {
        if (panelCode) panelCode.style.display = 'block';
        const title = document.getElementById('code-panel-title');
        if (title && btnElement) title.innerText = btnElement.innerText;
        
        document.getElementById('code-controls-schema').style.display = 'none';
        document.getElementById('code-controls-prompt').style.display = 'none';
        document.getElementById('jsoneditor_container').style.display = 'none';
        document.getElementById('prompt_editor_container').style.display = 'none';

        if (panelName === 'code-schemas') {
            document.getElementById('code-controls-schema').style.display = 'flex';
            document.getElementById('jsoneditor_container').style.display = 'block';
            setTimeout(() => {
                if (typeof initSchemaEditor === 'function') initSchemaEditor();
            }, 50);
        } else if (panelName === 'code-prompts') {
            document.getElementById('code-controls-prompt').style.display = 'flex';
            document.getElementById('prompt_editor_container').style.display = 'block';
            setTimeout(() => {
                if (typeof initPromptEditor === 'function') initPromptEditor();
            }, 50);
        } 
    }
}

function saveCurrentCodeFile() {
    // Verifica qual painel de código está ativo no momento
    const isSchemaVisible = document.getElementById('jsoneditor_container').style.display !== 'none';
    
    if (isSchemaVisible) {
        // Se estiver no painel de Schemas/Outputs
        if (typeof saveSelectedSchemaFile === 'function') {
            saveSelectedSchemaFile();
        } else {
            alert("Função de salvar schema não encontrada.");
        }
    } else {
        // Se estiver no painel de Prompts
        if (typeof savePromptFile === 'function') {
            savePromptFile();
        } else if (typeof savePromptMd === 'function') { // Caso ainda tenha o nome antigo em algum lugar
            savePromptMd();
        } else {
            alert("Função de salvar prompt não encontrada.");
        }
    }
}

function reloadCurrentCodeFile() {
    const isSchemaVisible = document.getElementById('jsoneditor_container').style.display !== 'none';
    
    if (isSchemaVisible) {
        if (typeof reloadCurrentSchemaFile === 'function') {
            reloadCurrentSchemaFile();
        }
    } else {
        if (typeof reloadCurrentPromptFile === 'function') {
            reloadCurrentPromptFile();
        } else {
            // Fallback caso a função específica não exista
            const select = document.getElementById('prompt_file_selector');
            if (select && select.value && typeof loadPromptFile === 'function') {
                loadPromptFile(select.value);
            }
        }
    }
}

function runTests() {
    // Chama a API do Python para abrir uma nova janela com os testes
    window.pywebview.api.open_test_window();
}