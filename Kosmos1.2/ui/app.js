const chat = document.getElementById("chat");
const input = document.getElementById("input");
const sendBtn = document.getElementById("send");
const newThreadBtn = document.getElementById("newThread");
const threadLabel = document.getElementById("thread");
const logPanel = document.getElementById("log");
const logPath = document.getElementById("logPath");
const copyPathBtn = document.getElementById("copyPath");

let threadId = localStorage.getItem("kosmos12.threadId");

function extractToolBlocks(text) {
  const blocks = [];
  const regex = /```tool\s*(shell|sh|bash)?\s*\n([\s\S]*?)```/gi;
  let match;
  while ((match = regex.exec(text)) !== null) {
    const cmd = (match[2] || "").trim();
    if (cmd) blocks.push({ cmd, type: "shell" });
  }
  return blocks;
}

function addMessage(role, text) {
  const wrapper = document.createElement("div");
  wrapper.className = "message";
  const bubble = document.createElement("div");
  bubble.className =
    role === "user" ? "bubble user" : role === "tool" ? "bubble tool" : "bubble ai";
  bubble.textContent = text;
  wrapper.appendChild(bubble);

  if (role === "ai") {
    const tools = extractToolBlocks(text);
    tools.forEach((tool) => {
      const card = document.createElement("div");
      card.className = "toolcard";
      const title = document.createElement("div");
      title.className = "tooltitle";
      title.textContent = "Shell Command";
      const pre = document.createElement("pre");
      pre.className = "toolcmd";
      pre.textContent = tool.cmd;
      const btn = document.createElement("button");
      btn.className = "toolrun";
      btn.textContent = "Run";
      btn.addEventListener("click", async () => {
        btn.disabled = true;
        btn.textContent = "Running...";
        const res = await fetch("/api/run_shell", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ cmd: tool.cmd, thread_id: threadId }),
        });
        const data = await res.json();
        addMessage("tool", data.combined || "[no output]");
        await refreshLog();
        btn.textContent = "Run";
        btn.disabled = false;
      });
      card.appendChild(title);
      card.appendChild(pre);
      card.appendChild(btn);
      wrapper.appendChild(card);
    });
  }

  chat.appendChild(wrapper);
  chat.scrollTop = chat.scrollHeight;
}

async function ensureThread() {
  if (threadId) return threadId;
  const res = await fetch("/api/new_thread", { method: "POST" });
  const data = await res.json();
  threadId = data.thread_id;
  localStorage.setItem("kosmos12.threadId", threadId);
  threadLabel.textContent = `Thread: ${threadId}`;
  return threadId;
}

async function loadMeta() {
  const res = await fetch("/api/meta");
  const data = await res.json();
  logPath.textContent = data.transcript_path || "—";
}

async function refreshLog() {
  const res = await fetch("/api/transcript");
  const text = await res.text();
  logPanel.textContent = text;
  logPanel.scrollTop = logPanel.scrollHeight;
}

async function send() {
  const text = input.value;
  if (!text.trim()) return;
  input.value = "";
  addMessage("user", text);
  const id = await ensureThread();
  const res = await fetch("/api/send", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text, thread_id: id }),
  });
  const data = await res.json();
  addMessage("ai", data.assistant_text || "[no response]");
  await refreshLog();
}

sendBtn.addEventListener("click", send);
input.addEventListener("keydown", (e) => {
  if ((e.metaKey || e.ctrlKey) && e.key === "Enter") {
    send();
  }
});

newThreadBtn.addEventListener("click", async () => {
  threadId = null;
  localStorage.removeItem("kosmos12.threadId");
  await ensureThread();
  chat.innerHTML = "";
});

copyPathBtn.addEventListener("click", async () => {
  const value = logPath.textContent || "";
  if (!value || value === "—") return;
  try {
    await navigator.clipboard.writeText(value);
  } catch {
    // ignore
  }
});

ensureThread();
loadMeta();
refreshLog();
setInterval(refreshLog, 2000);
