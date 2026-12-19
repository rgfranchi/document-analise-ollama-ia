// web/test/test-runner.js

// Variável global para guardar o container de resultados
let resultsContainer = null;

// Função que inicializa o runner (chamada no DOMContentLoaded)
function initTestRunner() {
    resultsContainer = document.getElementById('test-results');
    if (!resultsContainer) {
        // Se não existir, cria um fallback no body
        resultsContainer = document.createElement('div');
        resultsContainer.id = 'test-results';
        document.body.appendChild(resultsContainer);
    }
}

function it(description, testFunction) {
    // Se o container foi perdido (porque o teste limpou o DOM), recria
    if (!document.body.contains(resultsContainer)) {
        resultsContainer = document.createElement('div');
        resultsContainer.id = 'test-results';
        resultsContainer.style.cssText = 'background: white; padding: 20px; border-radius: 8px; margin-top: 20px;';
        document.body.appendChild(resultsContainer);
    }

    try {
        testFunction();
        const p = document.createElement('p');
        p.className = 'pass';
        p.style.color = 'green';
        p.textContent = `✅ ${description}`;
        resultsContainer.appendChild(p);
    } catch (error) {
        const p = document.createElement('p');
        p.className = 'fail';
        p.style.color = 'red';
        p.textContent = `❌ ${description}: ${error.message}`;
        resultsContainer.appendChild(p);
    }
}

function assertEqual(actual, expected, message = '') {
    if (JSON.stringify(actual) !== JSON.stringify(expected)) {
        throw new Error(`${message} Esperado: ${JSON.stringify(expected)}, Recebido: ${JSON.stringify(actual)}`);
    }
}

function assertTrue(value, message = '') {
    if (!value) {
        throw new Error(`${message} Valor esperado: true, Recebido: ${value}`);
    }
}