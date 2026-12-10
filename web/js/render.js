// web/js/render.js

let lastDebugData = null; // Variável global

function renderDynamicBlocks(dataObj, debugInfo = null) {
    const container = document.getElementById('results_container');
    container.innerHTML = "";

    if (debugInfo) {
        lastDebugData = debugInfo;
    }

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

    if (debugInfo) {
        lastDebugData = debugInfo;
    }
}

function copyBlock(uniqueId, btn) {
    const textarea = document.getElementById(`ta_${uniqueId}`);
    if (!textarea) return;
    textarea.select();
    textarea.setSelectionRange(0, 99999);
    navigator.clipboard.writeText(textarea.value).then(() => {
        const originalText = btn.innerText;
        btn.innerText = "✅ Copiado!";
        setTimeout(() => { btn.innerText = originalText; }, 2000);
    });
}

function toggleHeaders() {
    const includeHeader = document.getElementById('include_header').checked;
    const textareas = document.querySelectorAll('.broker-textarea');
    
    textareas.forEach(ta => {
        if (!ta.dataset.fullText) ta.dataset.fullText = ta.value;
        const fullText = ta.dataset.fullText;
        
        if (includeHeader) {
            ta.value = fullText;
        } else {
            const lines = fullText.split('\n');
            ta.value = lines.slice(2).join('\n').trim(); // Remove as 2 primeiras linhas
        }
    });
}

function copyAllResults() {
    const textareas = document.querySelectorAll('.broker-textarea');
    if (textareas.length === 0) return alert("Nenhum resultado para copiar.");
    
    let allText = "";
    textareas.forEach(ta => {
        allText += ta.value + "\n\n";
    });
    
    navigator.clipboard.writeText(allText.trim()).then(() => {
        alert("✅ Todos os resultados foram copiados!");
    });
}

function openLogModal() {
    if (!lastDebugData) {
        alert("Nenhum dado de log disponível. Execute um processamento primeiro.");
        return;
    }

    document.getElementById('log_time').value = lastDebugData.tempo_execucao + " segundos";
    
    // Formata a entrada (se for objeto, converte pra string)
    const inputStr = typeof lastDebugData.entrada_ia === 'object' 
        ? JSON.stringify(lastDebugData.entrada_ia, null, 2) 
        : lastDebugData.entrada_ia;
        
    document.getElementById('log_input').value = inputStr;
    
    // Formata a saída da IA
    document.getElementById('log_output').value = JSON.stringify(lastDebugData.saida_ia, null, 2);
    
    document.getElementById('log_modal').showModal();
}