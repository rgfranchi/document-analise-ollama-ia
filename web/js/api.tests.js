// // web/js/api.tests.js

// QUnit.module('Testes da API', function() {
//     QUnit.test('Deve mapear todas as chamadas corretamente', function(assert) {
//         // Mock do pywebview
//         window.pywebview = {
//             api: {
//                 get_initial_config: () => "ok",
//                 get_json_file: () => "ok",
//                 save_json_file: () => "ok",
//                 move_files: () => "ok",
//                 list_ollama_models: () => "ok",
//                 list_schema_files: () => "ok",
//                 get_schema_file: () => "ok",
//                 save_schema_file: () => "ok",
//                 delete_schema_file: () => "ok",
//                 select_folder: () => "ok",
//                 list_files: () => "ok",
//                 preview_pages: () => "ok",
//                 process_selected_files: () => "ok",
//                 process_raw_text: () => "ok",
//                 get_template_data: () => "ok",
//                 list_prompt_files: () => "ok",
//                 get_prompt_file: () => "ok",
//                 save_prompt_file: () => "ok",
//                 delete_prompt_file: () => "ok",
//                 save_template_pages: () => "ok"
//             }
//         };

//         assert.equal(API.getConfig(), "ok", "getConfig mapeado");
//         assert.equal(API.getJsonFile("x"), "ok", "getJsonFile mapeado");
//         assert.equal(API.saveJsonFile("x", {}), "ok", "saveJsonFile mapeado");
//         assert.equal(API.moveFiles("a", [], "b"), "ok", "moveFiles mapeado");
//         assert.equal(API.listOllamaModels(), "ok", "listOllamaModels mapeado");
//         assert.equal(API.listSchemaFiles(), "ok", "listSchemaFiles mapeado");
//         assert.equal(API.getSchemaFile("x"), "ok", "getSchemaFile mapeado");
//         assert.equal(API.saveSchemaFile("x", {}), "ok", "saveSchemaFile mapeado");
//         assert.equal(API.deleteSchemaFile("x"), "ok", "deleteSchemaFile mapeado");
//         assert.equal(API.selectFolder(), "ok", "selectFolder mapeado");
//         assert.equal(API.listFiles("a", "b", "c"), "ok", "listFiles mapeado");
//         assert.equal(API.previewPages("a", "b", "c"), "ok", "previewPages mapeado");
//         assert.equal(API.processSelectedFiles("a", [], "b", {}, "c"), "ok", "processSelectedFiles mapeado");
//         assert.equal(API.processRawText("a", "b", {}, "c"), "ok", "processRawText mapeado");
//         assert.equal(API.getTemplate("a", "b"), "ok", "getTemplate mapeado");
//         assert.equal(API.listPromptFiles(), "ok", "listPromptFiles mapeado");
//         assert.equal(API.getPromptFile("x"), "ok", "getPromptFile mapeado");
//         assert.equal(API.savePromptFile("x", "y"), "ok", "savePromptFile mapeado");
//         assert.equal(API.deletePromptFile("x"), "ok", "deletePromptFile mapeado");
//         assert.equal(API.saveTemplatePages("a", "b", []), "ok", "saveTemplatePages mapeado");
//     });
// });