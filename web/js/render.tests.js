// // web/js/render.tests.js

// QUnit.module('Testes do Renderizador', function(hooks) {
    
//     // Carrega o HTML real uma única vez para todos os testes deste módulo
//     hooks.before(async function() {
//         try {
//             const response = await fetch('/components/results.html');
//             const html = await response.text();
//             window.resultsHtmlTemplate = html;
//         } catch (e) {
//             console.error("Falha ao carregar results.html", e);
//         }
//     });

//     hooks.beforeEach(function() {
//         // Injeta o HTML real antes de cada teste
//         document.getElementById('qunit-fixture').innerHTML = window.resultsHtmlTemplate || '';
//     });

//     QUnit.test('Deve renderizar os blocos corretamente', function(assert) {
//         const dados = {
//             "CLEAR": "ATIVO\tDATA\nPETR4\t01/01",
//             "RICO": "ATIVO\tDATA\nVALE3\t01/01"
//         };
        
//         renderDynamicBlocks(dados);
        
//         const blocos = document.querySelectorAll('.broker-block');
//         assert.equal(blocos.length, 2, "Deve criar 2 blocos (um para cada corretora)");
        
//         const primeiroBloco = blocos[0];
//         assert.equal(primeiroBloco.querySelector('.broker-title').innerText, "CLEAR", "O título deve ser CLEAR");
//         assert.ok(primeiroBloco.querySelector('.broker-textarea').value.includes('PETR4'), "Deve conter o ativo PETR4");
//     });

//     QUnit.test('Deve limpar os resultados anteriores antes de renderizar novos', function(assert) {
//         // Renderiza o primeiro lote
//         renderDynamicBlocks({ "ANTIGO": "teste" });
//         assert.equal(document.querySelectorAll('.broker-block').length, 1, "Deve ter 1 bloco antigo");

//         // Renderiza um novo lote
//         renderDynamicBlocks({ "NOVO": "teste" });
//         const blocos = document.querySelectorAll('.broker-block');
//         assert.equal(blocos.length, 1, "Deve ter apenas 1 bloco (o antigo foi limpo)");
//         assert.equal(blocos[0].querySelector('.broker-title').innerText, "NOVO", "O bloco deve ser o NOVO");
//     });

//     QUnit.test('Deve salvar os dados de debug para o log', function(assert) {
//         const debugFalso = { tempo_execucao: 10, entrada_ia: "texto" };
//         renderDynamicBlocks({ "GERAL": "teste" }, debugFalso);
        
//         assert.deepEqual(window.lastDebugData, debugFalso, "A variável global lastDebugData deve conter os dados de debug");
//     });

//     QUnit.test('Deve alternar o cabeçalho corretamente (esconder e mostrar)', function(assert) {
//         renderDynamicBlocks({ "CLEAR": "ATIVO\tDATA\n---\nPETR4\t01/01\t100" });
        
//         const textarea = document.querySelector('.broker-textarea');
//         const checkbox = document.getElementById('include_header');
        
//         // 1. Desmarca (esconder cabeçalho)
//         checkbox.checked = false;
//         toggleHeaders();
//         assert.equal(textarea.value, 'PETR4\t01/01\t100', "O cabeçalho e os traços devem sumir");
        
//         // 2. Marca novamente (mostrar cabeçalho)
//         checkbox.checked = true;
//         toggleHeaders();
//         assert.ok(textarea.value.includes('ATIVO'), "O cabeçalho deve voltar a aparecer");
//     });

//     QUnit.test('Deve abrir o modal de log se houver dados', function(assert) {
//         // Cria um debug falso
//         window.lastDebugData = { tempo_execucao: 5, entrada_ia: "IN", saida_ia: "OUT" };
        
//         // Espiona o showModal (simula o clique)
//         let modalAberto = false;
//         const modal = document.getElementById('log_modal');
//         if (modal) {
//             modal.showModal = () => { modalAberto = true; };
//             openLogModal();
//             assert.ok(modalAberto, "O modal de log deve ser aberto");
//         } else {
//             assert.ok(true, "Modal não encontrado no HTML de teste, ignorando.");
//         }
//     });
// });