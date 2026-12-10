// js/api.js
const API = {
// Configurações
    getConfig: () => window.pywebview.api.get_initial_config(),
    getJsonFile: (filename) => window.pywebview.api.get_json_file(filename),
    saveJsonFile: (filename, data) => window.pywebview.api.save_json_file(filename, data),
    moveFiles: (sourceFolder, fileNames, destFolder) => window.pywebview.api.move_files(sourceFolder, fileNames, destFolder),
    listOllamaModels: () => window.pywebview.api.list_ollama_models(),

    listSchemaFiles: () => window.pywebview.api.list_schema_files(),
    getSchemaFile: (filename) => window.pywebview.api.get_schema_file(filename),
    saveSchemaFile: (filename, data) => window.pywebview.api.save_schema_file(filename, data),
    deleteSchemaFile: (filename) => window.pywebview.api.delete_schema_file(filename),

    // PDFs
    selectFolder: () => window.pywebview.api.select_folder(),
    listFiles: (folder, category, template) => window.pywebview.api.list_files(folder, category, template),
    previewPages: (path, category, template) => window.pywebview.api.preview_pages(path, category, template),
    processSelectedFiles: (folder, files, category, template, model) => window.pywebview.api.process_selected_files(folder, files, category, template, model),

    // Texto
    processRawText: (text, category, template, model) => window.pywebview.api.process_raw_text(text, category, template, model),

    // Prompts
    getTemplate: (category, templateId) =>  window.pywebview.api.get_template_data(category, templateId),

    listPromptFiles: () => window.pywebview.api.list_prompt_files(),
    getPromptFile: (filename) => window.pywebview.api.get_prompt_file(filename),
    savePromptFile: (filename, content) => window.pywebview.api.save_prompt_file(filename, content),
    deletePromptFile: (filename) => window.pywebview.api.delete_prompt_file(filename),

    // Páginas
    saveTemplatePages: (category, template, pages) => window.pywebview.api.save_template_pages(category, template, pages)
    
};