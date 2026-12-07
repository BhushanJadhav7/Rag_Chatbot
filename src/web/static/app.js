const messagesEl = document.getElementById("messages");
const chatForm = document.getElementById("chat-form");
const chatInput = document.getElementById("chat-input");
const sendBtn = document.getElementById("send-btn");

const pdfForm = document.getElementById("pdf-form");
const pdfInput = document.getElementById("pdf-input");
const pdfSubmit = document.getElementById("pdf-submit");
const pdfStatus = document.getElementById("pdf-status");
const dropzone = document.getElementById("dropzone");
const dropzoneText = document.getElementById("dropzone-text");

const urlForm = document.getElementById("url-form");
const urlInput = document.getElementById("url-input");
const urlSubmit = document.getElementById("url-submit");
const urlStatus = document.getElementById("url-status");

const sourcesList = document.getElementById("sources-list");
const chunkCount = document.getElementById("chunk-count");
const resetBtn = document.getElementById("reset-btn");
const sidebar = document.getElementById("sidebar");
const menuToggle = document.getElementById("menu-toggle");

if (menuToggle) {
  menuToggle.addEventListener("click", () => sidebar.classList.toggle("open"));
}

function escapeHtml(text) {
  return text
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function formatMarkdownLite(text) {
  let html = escapeHtml(text);
  // Code blocks
  html = html.replace(/```([\s\S]*?)```/g, (_, code) => `<pre><code>${code.trim()}</code></pre>`);
  // Inline code
  html = html.replace(/`([^`]+)`/g, "<code>$1</code>");
  // Bold
  html = html.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
  // Bullet lines
  html = html.replace(/(?:^|\n)[-*]\s+(.+)/g, "\n<li>$1</li>");
  html = html.replace(/(<li>.*<\/li>)/gs, "<ul>$1</ul>");
  // Line breaks outside pre
  html = html.replace(/\n/g, "<br>");
  return html;
}

function appendMessage(role, content, sources = [], isTyping = false) {
  const welcome = document.getElementById("welcome-screen");
  if (welcome) welcome.remove();

  const row = document.createElement("div");
  row.className = `msg-row ${role}`;

  const avatar = document.createElement("div");
  avatar.className = "avatar";
  avatar.textContent = role === "user" ? "You" : "AI";

  const body = document.createElement("div");
  body.className = "msg-body";

  const bubble = document.createElement("div");
  bubble.className = "msg-content";

  if (isTyping) {
    bubble.innerHTML = '<div class="typing-dots"><span></span><span></span><span></span></div>';
  } else if (role === "assistant") {
    bubble.innerHTML = formatMarkdownLite(content);
  } else {
    bubble.textContent = content;
  }

  body.appendChild(bubble);

  if (role === "assistant" && !isTyping) {
    const meta = document.createElement("div");
    meta.className = "msg-meta";

    sources.forEach((src) => {
      const pill = document.createElement("span");
      pill.className = "source-pill";
      pill.textContent = `📄 ${src}`;
      meta.appendChild(pill);
    });

    const copyBtn = document.createElement("button");
    copyBtn.type = "button";
    copyBtn.className = "copy-btn";
    copyBtn.textContent = "Copy";
    copyBtn.addEventListener("click", () => {
      navigator.clipboard.writeText(content);
      copyBtn.textContent = "Copied!";
      setTimeout(() => (copyBtn.textContent = "Copy"), 1500);
    });
    meta.appendChild(copyBtn);
    body.appendChild(meta);
  }

  row.appendChild(avatar);
  row.appendChild(body);
  messagesEl.appendChild(row);
  messagesEl.scrollTop = messagesEl.scrollHeight;
  return row;
}

function setFeedback(el, msg, type = "") {
  el.textContent = msg;
  el.className = `feedback ${type}`;
}

async function refreshSources() {
  try {
    const res = await fetch("/api/sources");
    if (!res.ok) return;
    const data = await res.json();
    chunkCount.textContent = `${data.total_chunks} chunks`;
    sourcesList.innerHTML = "";
    if (!data.sources || data.sources.length === 0) {
      sourcesList.innerHTML = '<li class="source-empty">No documents indexed yet.</li>';
      return;
    }
    data.sources.forEach((src) => {
      const li = document.createElement("li");
      li.className = "source-item";
      li.title = src;
      li.innerHTML = `<span class="source-dot"></span><span class="source-name">${escapeHtml(src)}</span>`;
      sourcesList.appendChild(li);
    });
  } catch (_) {}
}

async function sendMessage(question) {
  if (!question) return;
  appendMessage("user", question);
  chatInput.value = "";
  chatInput.style.height = "auto";
  chatInput.disabled = true;
  sendBtn.disabled = true;

  const typingRow = appendMessage("assistant", "", [], true);

  try {
    const res = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question }),
    });
    const data = await res.json();
    typingRow.remove();

    if (!res.ok) {
      appendMessage("assistant", `Error: ${data.detail || "Request failed"}`);
    } else {
      appendMessage("assistant", data.answer, data.sources || []);
    }
  } catch (err) {
    typingRow.remove();
    appendMessage("assistant", `Network error: ${err.message}`);
  } finally {
    chatInput.disabled = false;
    sendBtn.disabled = false;
    chatInput.focus();
  }
}

// Auto-resize & Enter-to-send
chatInput.addEventListener("input", () => {
  chatInput.style.height = "auto";
  chatInput.style.height = `${Math.min(chatInput.scrollHeight, 160)}px`;
});

chatInput.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    chatForm.dispatchEvent(new Event("submit"));
  }
});

chatForm.addEventListener("submit", (e) => {
  e.preventDefault();
  sendMessage(chatInput.value.trim());
});

// Starter prompt chips
document.querySelectorAll(".starter-chip").forEach((chip) => {
  chip.addEventListener("click", () => sendMessage(chip.dataset.prompt));
});

// Drag & Drop PDF handling
function updateDropzoneLabel(files) {
  if (!files || !files.length) {
    dropzoneText.innerHTML = 'Drop PDFs here or <span>browse</span>';
    return;
  }
  dropzoneText.textContent =
    files.length === 1 ? files[0].name : `${files.length} PDF files selected`;
}

pdfInput.addEventListener("change", () => updateDropzoneLabel(pdfInput.files));

["dragenter", "dragover"].forEach((evt) => {
  dropzone.addEventListener(evt, (e) => {
    e.preventDefault();
    dropzone.classList.add("dragover");
  });
});

["dragleave", "drop"].forEach((evt) => {
  dropzone.addEventListener(evt, (e) => {
    e.preventDefault();
    dropzone.classList.remove("dragover");
  });
});

dropzone.addEventListener("drop", (e) => {
  if (e.dataTransfer.files.length) {
    pdfInput.files = e.dataTransfer.files;
    updateDropzoneLabel(pdfInput.files);
  }
});

pdfForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  if (!pdfInput.files.length) {
    setFeedback(pdfStatus, "Select at least one PDF.", "err");
    return;
  }

  const formData = new FormData();
  for (const file of pdfInput.files) {
    formData.append("files", file);
  }

  pdfSubmit.disabled = true;
  setFeedback(pdfStatus, "Indexing PDFs...");

  try {
    const res = await fetch("/api/ingest/pdf", { method: "POST", body: formData });
    const data = await res.json();
    if (!res.ok) {
      setFeedback(pdfStatus, data.detail || "Upload failed", "err");
    } else {
      const total = data.items.reduce((sum, item) => sum + item.chunks_added, 0);
      setFeedback(pdfStatus, `Indexed ${data.items.length} PDF(s) (${total} chunks).`, "ok");
      pdfInput.value = "";
      updateDropzoneLabel(null);
      await refreshSources();
    }
  } catch (err) {
    setFeedback(pdfStatus, err.message, "err");
  } finally {
    pdfSubmit.disabled = false;
  }
});

urlForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const urls = urlInput.value
    .split("\n")
    .map((u) => u.trim())
    .filter(Boolean);
  if (!urls.length) {
    setFeedback(urlStatus, "Enter at least one URL.", "err");
    return;
  }

  urlSubmit.disabled = true;
  setFeedback(urlStatus, "Fetching & indexing URLs...");

  try {
    const res = await fetch("/api/ingest/urls", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ urls }),
    });
    const data = await res.json();
    if (!res.ok) {
      setFeedback(urlStatus, data.detail || "Failed to index URLs", "err");
    } else {
      setFeedback(urlStatus, `Indexed ${data.items[0].chunks_added} chunks.`, "ok");
      urlInput.value = "";
      await refreshSources();
    }
  } catch (err) {
    setFeedback(urlStatus, err.message, "err");
  } finally {
    urlSubmit.disabled = false;
  }
});

resetBtn.addEventListener("click", async () => {
  try {
    const res = await fetch("/api/reset", { method: "POST" });
    if (res.ok) {
      location.reload();
    }
  } catch (_) {}
});
