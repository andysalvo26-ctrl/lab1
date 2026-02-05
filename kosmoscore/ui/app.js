const feed = document.getElementById("feed");
const input = document.getElementById("input");
const sendBtn = document.getElementById("send");
const undoBtn = document.getElementById("undo");
const logPath = document.getElementById("logpath");

function extractToolBlocks(text) {
  const blocks = [];
  const regex = /```tool\s*(read|write|shell)?\s*\n([\s\S]*?)```/gi;
  let match;
  while ((match = regex.exec(text)) !== null) {
    const kind = (match[1] || "shell").toLowerCase();
    const body = (match[2] || "").trim();
    if (body) blocks.push({ kind, body });
  }
  return blocks;
}

function addBubble(role, text) {
  const bubble = document.createElement("div");
  bubble.className = role === "user" ? "bubble user" : role === "tool" ? "bubble tool" : "bubble ai";
  bubble.textContent = text;
  feed.appendChild(bubble);
  feed.scrollTop = feed.scrollHeight;
}

function addToolCard(cmd, autoRan) {
  if (autoRan) return;
  const card = document.createElement("div");
  card.className = "toolcard";
  const pre = document.createElement("pre");
  pre.className = "toolcmd";
  pre.textContent = cmd;
  const btn = document.createElement("button");
  btn.className = "toolrun";
  btn.textContent = "Run";
  btn.addEventListener("click", async () => {
    btn.disabled = true;
    btn.textContent = "Running...";
    const res = await fetch("/api/run_shell", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ cmd }),
    });
    const data = await res.json();
    addBubble("tool", data.text || "(no output)");
    await refresh();
    btn.textContent = "Run";
    btn.disabled = false;
  });
  card.appendChild(pre);
  card.appendChild(btn);
  feed.appendChild(card);
  feed.scrollTop = feed.scrollHeight;
}

async function refresh() {
  const res = await fetch("/api/log");
  const data = await res.json();
  logPath.textContent = `Log: ${data.log_path}`;
}

async function send() {
  const text = input.value;
  if (!text.trim()) return;
  input.value = "";
  addBubble("user", text);
  const res = await fetch("/api/send", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text }),
  });
  const data = await res.json();
  addBubble("ai", data.assistant_text || "(no response)");
  const autoRanSet = new Set(data.auto_ran || []);
  const tools = extractToolBlocks(data.assistant_text || "");
  tools.forEach((t) => {
    if (t.kind === "shell") {
      addToolCard(t.body, autoRanSet.has(t.body));
    }
  });
  (data.auto_outputs || []).forEach((out) => addBubble("tool", out));
  await refresh();
}

sendBtn.addEventListener("click", send);
input.addEventListener("keydown", (e) => {
  if ((e.metaKey || e.ctrlKey) && e.key === "Enter") send();
});

undoBtn.addEventListener("click", async () => {
  const res = await fetch("/api/undo", { method: "POST" });
  const data = await res.json();
  addBubble("tool", data.text || "Nothing to undo.");
  await refresh();
});

refresh();
