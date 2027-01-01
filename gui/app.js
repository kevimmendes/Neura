(() => {
  "use strict";

  const $ = (id) => document.getElementById(id);

  const chatLog = $("chatLog");
  const chatForm = $("chatForm");
  const chatInput =
    $("chatInput") || $("messageInput") || $("userInput") || $("input") ||
    document.querySelector("[data-chat-input]") ||
    document.querySelector('input[type="text"], textarea');
  const sendBtn =
    $("sendBtn") || $("sendButton") ||
    (chatForm ? chatForm.querySelector('button[type="submit"], button') : null) ||
    document.querySelector("[data-send-btn]");
  const micBtn = $("micBtn") || document.querySelector("[data-mic-btn]");
  const statusText = $("statusText");
  const statusPill = $("statusPill");
  const modeBtns = Array.from(document.querySelectorAll(".mode-btn[data-mode]"));

  let busy = false;
  let recognition = null;
  let listening = false;

  const escapeHtml = (s) =>
    String(s ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");

  const scrollChat = () => {
    if (!chatLog) return;
    chatLog.scrollTop = chatLog.scrollHeight;
  };

  const setStatus = (state, text) => {
    if (statusText) statusText.textContent = text;
    if (!statusPill) return;
    statusPill.classList.remove("is-online", "is-busy", "is-error");
    if (state === "busy") statusPill.classList.add("is-busy");
    else if (state === "error") statusPill.classList.add("is-error");
    else statusPill.classList.add("is-online");
  };

  const setBusy = (value) => {
    busy = value;
    if (chatInput) chatInput.disabled = value;
    if (sendBtn) sendBtn.disabled = value;
    if (value) {
      setStatus("busy", "pensando...");
      if (window.Holo && typeof window.Holo.setSpeaking === "function") {
        window.Holo.setSpeaking(true);
      }
    } else {
      if (window.Holo && typeof window.Holo.setSpeaking === "function") {
        window.Holo.setSpeaking(false);
      }
      if (chatInput) chatInput.focus();
    }
  };

  const appendMessage = (role, text, opts = {}) => {
    if (!chatLog) return null;
    const wrap = document.createElement("div");
    wrap.className = "msg " + (role === "user" ? "msg-user" : "msg-neura");

    const meta = document.createElement("div");
    meta.className = "msg-meta";
    meta.textContent = role === "user" ? "Tu" : "NEURA";

    const body = document.createElement("div");
    body.className = "msg-body";
    body.innerHTML = escapeHtml(text).replace(/\n/g, "<br>");

    wrap.appendChild(meta);
    wrap.appendChild(body);

    if (Array.isArray(opts.sources) && opts.sources.length > 0) {
      const details = document.createElement("details");
      details.className = "msg-sources";

      const summary = document.createElement("summary");
      summary.textContent = "Fontes (" + opts.sources.length + ")";
      details.appendChild(summary);

      const list = document.createElement("ul");
      for (const src of opts.sources) {
        const li = document.createElement("li");
        const title = escapeHtml(src && src.title ? src.title : "Fonte");
        const url = typeof (src && src.url) === "string" ? src.url : "";
        if (url && /^https?:\/\//i.test(url)) {
          const safeHref = escapeHtml(url);
          li.innerHTML =
            '<a href="' +
            safeHref +
            '" target="_blank" rel="noopener noreferrer">' +
            title +
            "</a>";
        } else {
          li.innerHTML = title;
        }
        list.appendChild(li);
      }
      details.appendChild(list);
      wrap.appendChild(details);
    }

    chatLog.appendChild(wrap);
    scrollChat();
    return wrap;
  };

  const appendSystemNote = (text) => {
    if (!chatLog) return;
    const note = document.createElement("div");
    note.className = "msg msg-system";
    note.innerHTML = '<span class="msg-system-text">' + escapeHtml(text) + "</span>";
    chatLog.appendChild(note);
    scrollChat();
  };

  async function sendMessage() {
    if (!chatInput || busy) return;
    const message = chatInput.value.trim();
    if (!message) return;

    appendMessage("user", message);
    chatInput.value = "";
    setBusy(true);

    if (window.Holo && typeof window.Holo.pulse === "function") {
      window.Holo.pulse(1.2);
    }

    try {
      const res = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message }),
      });

      let data = null;
      try {
        data = await res.json();
      } catch (_) {
        data = null;
      }

      if (!res.ok || !data || data.ok === false) {
        const err =
          (data && (data.error || data.text)) ||
          "Erro ao comunicar com o servidor.";
        appendMessage("neura", "Falha: " + String(err));
        setStatus("error", "erro");
        if (window.Holo && typeof window.Holo.setSpeaking === "function") {
          window.Holo.setSpeaking(false);
        }
        window.setTimeout(() => {
          if (!busy) setStatus("online", "online");
        }, 1200);
        return;
      }

      const text = typeof data.text === "string" && data.text ? data.text : "(sem resposta)";
      const sources = Array.isArray(data.sources) ? data.sources : [];
      appendMessage("neura", text, { sources });

      if (window.Holo && typeof window.Holo.pulse === "function") {
        window.Holo.pulse(0.9);
      }
    } catch (_) {
      appendMessage("neura", "Falha: não consegui ligar ao backend da NEURA.");
      setStatus("error", "offline");
      window.setTimeout(() => {
        if (!busy) setStatus("online", "online");
      }, 1200);
    } finally {
      setBusy(false);
    }
  }

  function bindModes() {
    if (!modeBtns.length) return;
    modeBtns.forEach((btn) => {
      btn.addEventListener("click", () => {
        const mode = btn.getAttribute("data-mode") || "chat";
        modeBtns.forEach((b) => b.classList.toggle("is-active", b === btn));
        if (window.Holo && typeof window.Holo.setMode === "function") {
          window.Holo.setMode(mode);
        }
      });
    });
  }

  function setupMic() {
    if (!micBtn) return;
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SR) {
      micBtn.addEventListener("click", () => {
        appendSystemNote("Ditado indisponível neste navegador.");
      });
      return;
    }

    recognition = new SR();
    recognition.lang = "pt-PT";
    recognition.interimResults = true;
    recognition.continuous = false;

    let baseValue = "";

    recognition.onstart = () => {
      listening = true;
      micBtn.classList.add("is-listening");
      baseValue = chatInput && chatInput.value ? chatInput.value + " " : "";
    };

    recognition.onresult = (event) => {
      if (!chatInput) return;
      let transcript = "";
      for (let i = event.resultIndex; i < event.results.length; i++) {
        const result = event.results[i];
        if (result && result[0] && typeof result[0].transcript === "string") {
          transcript += result[0].transcript;
        }
      }
      chatInput.value = (baseValue + transcript).trimStart();
    };

    recognition.onerror = () => {
      listening = false;
      micBtn.classList.remove("is-listening");
    };

    recognition.onend = () => {
      listening = false;
      micBtn.classList.remove("is-listening");
      if (chatInput) chatInput.focus();
    };

    micBtn.addEventListener("click", () => {
      if (busy) return;
      if (listening) {
        try {
          recognition.stop();
        } catch (_) {}
        return;
      }
      try {
        recognition.start();
      } catch (_) {
        appendSystemNote("Não foi possível iniciar o ditado.");
      }
    });
  }

  function bindChat() {
    if (chatForm) {
      chatForm.addEventListener("submit", (e) => {
        e.preventDefault();
        sendMessage();
      });
    }

    if (chatInput) {
      chatInput.addEventListener("keydown", (e) => {
        if (e.key === "Enter" && !e.shiftKey) {
          e.preventDefault();
          sendMessage();
        }
      });
    }

    if (sendBtn && !chatForm) {
      sendBtn.addEventListener("click", (e) => {
        e.preventDefault();
        sendMessage();
      });
    }
  }

  function boot() {
    bindModes();
    setupMic();
    bindChat();
    setStatus("online", "online");
    if (chatInput) chatInput.focus();
    scrollChat();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
})();
