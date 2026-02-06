const generateBtn = document.getElementById("generate");
const statusEl = document.getElementById("status");
const snapshotEl = document.getElementById("snapshot");
const downloadsEl = document.getElementById("downloads");
const modelEl = document.getElementById("model");
const modeEl = document.getElementById("mode");
const enhanceEl = document.getElementById("enhance");
const extraSourcesEl = document.getElementById("extraSources");
const includeExternalEl = document.getElementById("includeExternal");

const storedModel = localStorage.getItem("shipfirst_model");
const storedMode = localStorage.getItem("shipfirst_mode");
const storedEnhance = localStorage.getItem("shipfirst_enhance");
const storedIncludeExternal = localStorage.getItem("shipfirst_include_external");

if (storedModel) modelEl.value = storedModel;
if (storedMode) modeEl.value = storedMode;
if (storedEnhance) enhanceEl.checked = storedEnhance === "true";
if (storedIncludeExternal) includeExternalEl.checked = storedIncludeExternal === "true";

async function generate() {
  let url = document.getElementById("url").value.trim();
  if (url && !/^https?:\/\//i.test(url)) {
    url = "https://" + url;
  }
  const stage = document.getElementById("stage").value;
  const notes = document.getElementById("notes").value.trim();
  const model = modelEl.value;
  const mode = modeEl.value;
  const enhance = enhanceEl.checked;
  const extraSources = extraSourcesEl.value.trim();
  const includeExternal = includeExternalEl.checked;
  if (!url) {
    statusEl.textContent = "Please enter a website URL.";
    return;
  }
  statusEl.textContent = "Working…";
  snapshotEl.innerHTML = "";
  downloadsEl.innerHTML = "";
  generateBtn.disabled = true;

  localStorage.setItem("shipfirst_model", model);
  localStorage.setItem("shipfirst_mode", mode);
  localStorage.setItem("shipfirst_enhance", String(enhance));
  localStorage.setItem("shipfirst_include_external", String(includeExternal));

  const res = await fetch("/api/generate", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      url,
      stage,
      notes,
      model,
      mode,
      enhance,
      extra_sources: extraSources,
      include_external: includeExternal,
    }),
  });
  const data = await res.json();
  if (data.error) {
    statusEl.textContent = data.detail ? `${data.error} (${data.detail})` : data.error;
    generateBtn.disabled = false;
    return;
  }
  let statusMsg = "Done.";
  if (data.llm_used) {
    statusMsg = "Done. LLM enhancement applied.";
  } else if (data.llm_note) {
    statusMsg = `Done. ${data.llm_note}`;
  }
  (data.snapshot || []).forEach((s) => {
    const li = document.createElement("li");
    li.textContent = s;
    snapshotEl.appendChild(li);
  });
  if (Array.isArray(data.downloads)) {
    const pdfs = data.downloads.filter((item) => item.url.endsWith(".pdf"));
    if (!pdfs.length) {
      statusMsg += " PDF export unavailable (install pandoc).";
    }
    pdfs.forEach((item) => {
      const a = document.createElement("a");
      a.href = item.url;
      a.textContent = item.label;
      downloadsEl.appendChild(a);
    });
  }
  statusEl.textContent = statusMsg;
  generateBtn.disabled = false;
}

generateBtn.addEventListener("click", generate);
