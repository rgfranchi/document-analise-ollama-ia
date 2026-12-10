// web/js/text_manager.js

async function processRawText() {
    const text = document.getElementById('raw_text').value;
    const template_id = document.getElementById('text_action_template').value;
    const model = document.getElementById('ai_model').value;
    const category = "texto";
    const msgDiv = document.getElementById('execution_msg');
    const container = document.getElementById('results_container');

    if (!text.trim()) {
        msgDiv.innerText = "⚠️ Cole algum texto primeiro.";
        return;
    }
    msgDiv.innerText = "⏳ Preparando processamento...";
    container.innerHTML = "";
    
    try {
        // === 1. INJEÇÃO DOS ARQUIVOS (IGUAL AO PDF) ===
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
        // =========================================

        msgDiv.innerText = "⏳ Processando texto...";
        
        // Envia o template completo
        const response = await API.processRawText(text, category, finalTemplate, model);
        
        if (response.status === 'success') {
            msgDiv.innerText = `✅ ${response.message}`;
            renderDynamicBlocks(response.data, response.debug);
        } else {
            msgDiv.innerText = "❌ Erro";
            container.innerHTML = `<p style="color:red">${response.message}</p>`;
        }
    } catch (e) {
        msgDiv.innerText = "❌ Erro na preparação";
        container.innerHTML = `<p style="color:red">${e.message}</p>`;
    }
}