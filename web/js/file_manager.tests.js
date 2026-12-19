QUnit.module('File Manager - loadFiles()', function(hooks) {
    let htmlReal = "";

    hooks.before(async function() {
        try {
            const response = await fetch('/components/tab-pdf.html');
            htmlReal = await response.text();
        } catch (e) {
            console.error("Erro ao carregar o HTML:", e);
        }
    });

    hooks.beforeEach(function() {
        document.getElementById('qunit-fixture').innerHTML = htmlReal;
    });

    QUnit.test('Deve listar os arquivos na tabela', function(assert) {
        const done = assert.async(); 

        if (!htmlReal) {
            assert.ok(false, "O HTML não carregou.");
            done();
            return;
        }

        // MOCK DA API
        window.API = {
            listFiles: () => Promise.resolve({
                status: 'success',
                files: [
                    { name: "nota1.pdf", processed: false },
                    { name: "nota2.pdf", processed: true }
                ]
            })
        };

        // Configura os inputs
        document.getElementById('folder_path').value = "/pasta/teste";
        document.getElementById('pdf_action_template').value = "nota";

        // Chama a função e espera um tempo para o navegador renderizar as linhas
        loadFiles().then(() => {
            setTimeout(() => {
                const linhas = document.querySelectorAll('#file_list_body tr');
                console.log("DEBUG Teste - Linhas encontradas após loadFiles:", linhas.length);
                
                assert.equal(linhas.length, 2, "A tabela deve ter 2 linhas renderizadas");
                
                if (linhas.length > 0) {
                    const statusLinha1 = linhas[0].querySelector('td:last-child').innerText;
                    assert.equal(statusLinha1, "Pendente", "O primeiro arquivo deve estar Pendente");
                }
                
                done();
            }, 100); // Espera 100ms
        }).catch(err => {
            assert.ok(false, "Erro na Promise: " + err);
            done();
        });
    });
});