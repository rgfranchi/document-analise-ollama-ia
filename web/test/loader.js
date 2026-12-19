// web/test/loader.js

// Lista APENAS dos arquivos do APP (na ordem de dependência)
const appFiles = [
    'api.js',
    'render.js',
    'file_manager.js',
    'text_manager.js',
    'template_editor.js',
    'schema_editor.js',
    'prompt_editor.js',
    'ui.js'
];

async function loadScripts() {
    // 1. Define o caminho base: o loader está em web/test/, então sobe 1 nível (../js/)
    const baseDir = '../js/';

    // 2. Carrega os arquivos do app
    for (const file of appFiles) {
        await loadScript(baseDir + file);
    }

    // 3. Carrega o QUnit (sobe 2 níveis para achar o vendor)
    await loadScript('../vendor/qunit/qunit-2.20.0.js');

    // 4. Carrega os testes automaticamente da pasta ../js/
    for (const appFile of appFiles) {
        // Cria o nome do teste: api.js -> api.tests.js
        const testFile = appFile.replace(/\.js$/, '.tests.js');
        
        // Tenta carregar da pasta js/
        try {
            await loadScript(baseDir + testFile, false); 
        } catch (e) {
            // Ignora se o teste ainda não foi criado
        }
    }
}

function loadScript(src, throwError = true) {
    return new Promise((resolve, reject) => {
        const script = document.createElement('script');
        script.src = src;
        
        script.onload = () => {
            console.log(`✅ Carregado: ${src}`);
            resolve();
        };
        
        script.onerror = () => {
            if (throwError) {
                console.error(`❌ Erro fatal ao carregar: ${src}`);
                reject(new Error(`Falha ao carregar ${src}`));
            } else {
                console.log(`ℹ️ Teste não encontrado (ignorando): ${src}`);
                resolve();
            }
        };
        
        document.head.appendChild(script);
    });
}

window.addEventListener('DOMContentLoaded', () => {
    loadScripts().catch(console.error);
});