// js/main.js

window.addEventListener("pywebviewready", async () => {
  try {
    // 1. Monta a interface (injeta os HTMLs)
    await initLayout();

    // 2. Carrega as configurações do backend
    const config = await API.getConfig();

    // 3. Popula os campos iniciais
    populateInitialConfig(config);

    await populateOllamaModels();

    // 4. INICIALIZA O EDITOR JSON AQUI, APÓS O HTML ESTAR NA TELA
    // Se a aba de config já estiver ativa (por padrão), inicializa os editores
    if (document.getElementById("tab-config").classList.contains("active")) {
      setTimeout(() => {
        if (typeof initJsonEditor === "function") initJsonEditor();
        if (typeof initSchemaEditor === "function") initSchemaEditor();
      }, 200); // Delay maior para garantir o DOM
    }
  } catch (error) {
    console.error("Erro na inicialização:", error);
  }
});

function populateInitialConfig(config) {
  // Preenche pastas e configurações
  const folderInput = document.getElementById("folder_path");
  if (folderInput) folderInput.value = config.folder_path || "";

  const templates = config.templates;

  // Popula os dropdowns de PDF e Texto
  if (templates.pdf) {
    const selectPdf = document.getElementById("pdf_action_template");
    templates.pdf.templates.forEach((t) => {
      const opt = document.createElement("option");
      opt.value = t.id;
      opt.textContent = t.name;
      selectPdf.appendChild(opt);
    });
  }

  if (templates.texto) {
    const selectText = document.getElementById("text_action_template");
    templates.texto.templates.forEach((t) => {
      const opt = document.createElement("option");
      opt.value = t.id;
      opt.textContent = t.name;
      selectText.appendChild(opt);
    });
  }

    const destInput = document.getElementById('destination_folder');
    if (destInput) destInput.value = config.destination_folder || "";
}

async function populateOllamaModels() {
  const select = document.getElementById("ai_model");
  if (!select) return;

  try {
    const models = await API.listOllamaModels();

    // Limpa as opções fixas
    select.innerHTML = "";

    if (models.length === 0) {
      select.innerHTML = '<option value="">Nenhum modelo instalado</option>';
      return;
    }

    models.forEach((model) => {
      const opt = document.createElement("option");
      opt.value = model;
      opt.textContent = model;
      select.appendChild(opt);
    });

    // Tenta selecionar o qwen2.5:14b por padrão, senão pega o primeiro
    const preferred = models.find((m) => m.includes("qwen2.5:14b"));
    if (preferred) {
      select.value = preferred;
    } else if (models.length > 0) {
      select.value = models[0];
    }
  } catch (e) {
    console.error("Erro ao popular modelos:", e);
  }
}
