/* code_explorer.js — real project file tree + source viewer, backed by /api/source/* */

function iconFor(node) {
  if (node.type === "folder") return "folder";
  const ext = node.name.split(".").pop();
  return { py: "file-code", html: "file-code", css: "file-code", js: "file-code", sql: "database", md: "file-text" }[ext] || "file";
}

function renderNode(node, depth = 0) {
  if (node.type === "folder") {
    const children = (node.children || []).map(c => renderNode(c, depth + 1)).join("");
    return `
      <div class="tree-node">
        <div class="tree-row" data-toggle-folder>
          <i data-lucide="chevron-right" style="width:12px;height:12px;"></i>
          <i data-lucide="${iconFor(node)}"></i> ${node.name}
        </div>
        <div class="tree-children">${children}</div>
      </div>`;
  }
  return `
    <div class="tree-row" data-file="${node.path}">
      <i data-lucide="${iconFor(node)}"></i> ${node.name}
    </div>`;
}

async function loadTree() {
  try {
    const tree = await API.get("/api/source/tree");
    document.getElementById("fileTree").innerHTML = renderNode(tree);
    lucide.createIcons();
    attachTreeHandlers();
  } catch (e) {
    document.getElementById("fileTree").innerHTML = `<p class="muted small">Failed to load tree: ${e.message}</p>`;
  }
}

function attachTreeHandlers() {
  document.querySelectorAll("[data-toggle-folder]").forEach(row => {
    row.addEventListener("click", () => {
      const children = row.nextElementSibling;
      const icon = row.querySelector("[data-lucide='chevron-right'], [data-lucide='chevron-down']");
      const isOpen = children.style.display !== "none";
      children.style.display = isOpen ? "none" : "block";
      if (icon) icon.setAttribute("data-lucide", isOpen ? "chevron-right" : "chevron-down");
      lucide.createIcons();
    });
  });
  document.querySelectorAll("[data-file]").forEach(row => {
    row.addEventListener("click", () => openFile(row.dataset.file, row));
  });
}

async function openFile(path, rowEl) {
  document.querySelectorAll(".tree-row.active-file").forEach(r => r.classList.remove("active-file"));
  if (rowEl) rowEl.classList.add("active-file");
  document.getElementById("currentFilePath").textContent = path;
  document.getElementById("codeBlock").textContent = "Loading…";
  try {
    const data = await API.get("/api/source/file?path=" + encodeURIComponent(path));
    document.getElementById("codeBlock").textContent = data.content;
    document.getElementById("currentFileSize").textContent = `${data.content.length.toLocaleString()} characters`;
  } catch (e) {
    document.getElementById("codeBlock").textContent = `// Could not load file: ${e.message}`;
  }
}

document.getElementById("downloadZipBtn").addEventListener("click", () => {
  window.location.href = "/api/project/export";
});

loadTree();
// Auto-open app.py on first load for a quick "yes, this is real" glance
setTimeout(() => openFile("app.py"), 600);
