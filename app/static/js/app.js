/**
 * Smart AI CRM - Frontend Interactions & Dynamic Engine
 */

document.addEventListener("DOMContentLoaded", () => {
  // 1. Mobile Sidebar Toggle
  const mobileToggle = document.getElementById("mobileToggle");
  const sidebar = document.querySelector(".app-sidebar");
  if (mobileToggle && sidebar) {
    mobileToggle.addEventListener("click", () => {
      sidebar.classList.toggle("show");
    });
  }

  // 2. Global Modal Triggers
  document.querySelectorAll("[data-modal-target]").forEach((trigger) => {
    trigger.addEventListener("click", (e) => {
      e.preventDefault();
      const targetId = trigger.getAttribute("data-modal-target");
      openModal(targetId);
    });
  });

  document.querySelectorAll(".modal-close, [data-modal-close]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const modal = btn.closest(".modal-backdrop");
      if (modal) closeModal(modal.id);
    });
  });

  // Close modal when clicking on backdrop
  document.querySelectorAll(".modal-backdrop").forEach((modal) => {
    modal.addEventListener("click", (e) => {
      if (e.target === modal) {
        closeModal(modal.id);
      }
    });
  });

  // 3. AI Assistant Chat Handling (if on AI Assistant page)
  initAIAssistant();

  // 4. Light/Dark Mode Theme Initialization
  initThemeToggle();
});

// Theme Toggle Engine
function initThemeToggle() {
  const themeBtn = document.getElementById("themeToggleBtn");
  const savedTheme = localStorage.getItem("nexora_theme") || "light";
  
  if (savedTheme === "dark") {
    document.documentElement.setAttribute("data-theme", "dark");
    updateThemeIcon(true);
  }
  // Apply dark mode to any existing charts
  applyChartTheme(savedTheme === "dark");

  if (themeBtn) {
    themeBtn.addEventListener("click", () => {
      const isDark = document.documentElement.getAttribute("data-theme") === "dark";
      if (isDark) {
        document.documentElement.removeAttribute("data-theme");
        localStorage.setItem("nexora_theme", "light");
        updateThemeIcon(false);
        applyChartTheme(false);
      } else {
        document.documentElement.setAttribute("data-theme", "dark");
        localStorage.setItem("nexora_theme", "dark");
        updateThemeIcon(true);
        applyChartTheme(true);
      }
    });
  }
}

function applyChartTheme(isDark) {
  if (typeof Chart === 'undefined') return;
  Chart.defaults.color = isDark ? '#94A3B8' : '#64748B';
  Chart.defaults.borderColor = isDark ? '#1E293B' : '#E2E8F0';
  Chart.defaults.backgroundColor = isDark ? '#131B2E' : '#FFFFFF';
}

function updateThemeIcon(isDark) {
  const icon = document.getElementById("themeIcon");
  if (!icon) return;
  if (isDark) {
    // Sun icon
    icon.innerHTML = `<circle cx="12" cy="12" r="5"></circle><line x1="12" y1="1" x2="12" y2="3"></line><line x1="12" y1="21" x2="12" y2="23"></line><line x1="4.22" y1="4.22" x2="5.64" y2="5.64"></line><line x1="18.36" y1="18.36" x2="19.78" y2="19.78"></line><line x1="1" y1="12" x2="3" y2="12"></line><line x1="21" y1="12" x2="23" y2="12"></line><line x1="4.22" y1="19.78" x2="5.64" y2="18.36"></line><line x1="18.36" y1="5.64" x2="19.78" y2="4.22"></line>`;
  } else {
    // Moon icon
    icon.innerHTML = `<path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"></path>`;
  }
}

// Modal Helpers
function openModal(modalId) {
  const modal = document.getElementById(modalId);
  if (modal) {
    modal.classList.add("show");
    document.body.style.overflow = "hidden";
  }
}

function closeModal(modalId) {
  const modal = document.getElementById(modalId);
  if (modal) {
    modal.classList.remove("show");
    document.body.style.overflow = "";
  }
}

// AI Assistant Chat Logic
function initAIAssistant() {
  const chatMessages = document.getElementById("chatMessages");
  const chatInput = document.getElementById("chatInput");
  const sendBtn = document.getElementById("sendBtn");
  if (!chatMessages || !chatInput || !sendBtn) return;

  const getCsrfToken = () => {
    const meta = document.querySelector('meta[name="csrf-token"]');
    return meta ? meta.getAttribute("content") : "";
  };

  const appendMessage = (text, sender, source = null) => {
    const bubble = document.createElement("div");
    bubble.className = `chat-bubble ${sender}`;

    if (source) {
      const srcDiv = document.createElement("div");
      srcDiv.className = "chat-bubble-source";
      srcDiv.textContent = source;
      bubble.appendChild(srcDiv);
    }

    const contentDiv = document.createElement("div");
    // Simple markdown renderer for headers, bold, code blocks and lists
    let formatted = text
      .replace(/### (.*?)\n/g, "<h3>$1</h3>")
      .replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>")
      .replace(/```([\s\S]*?)```/g, "<pre><code>$1</code></pre>")
      .replace(/- (.*?)\n/g, "<li>$1</li>")
      .replace(/\n\n/g, "<br><br>");

    if (formatted.includes("<li>")) {
      formatted = formatted.replace(/(<li>.*?<\/li>)+/g, "<ul>$&</ul>");
    }

    contentDiv.innerHTML = formatted;
    bubble.appendChild(contentDiv);

    chatMessages.appendChild(bubble);
    chatMessages.scrollTop = chatMessages.scrollHeight;
  };

  const handleSend = async () => {
    const msg = chatInput.value.trim();
    if (!msg) return;

    appendMessage(msg, "user");
    chatInput.value = "";
    chatInput.disabled = true;
    sendBtn.disabled = true;

    // Loading indicator
    const loadingBubble = document.createElement("div");
    loadingBubble.className = "chat-bubble ai loading";
    loadingBubble.id = "aiLoading";
    loadingBubble.innerHTML = "<em>Analyzing CRM database & generating insights...</em>";
    chatMessages.appendChild(loadingBubble);
    chatMessages.scrollTop = chatMessages.scrollHeight;

    try {
      const response = await fetch("/client/ai-assistant", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-CSRFToken": getCsrfToken(),
        },
        body: JSON.stringify({ message: msg }),
      });

      const loadingElem = document.getElementById("aiLoading");
      if (loadingElem) loadingElem.remove();

      if (response.ok) {
        const data = await response.json();
        appendMessage(data.message, "ai", data.source);
      } else {
        appendMessage("Unable to generate advice right now. Please try again.", "ai");
      }
    } catch (err) {
      const loadingElem = document.getElementById("aiLoading");
      if (loadingElem) loadingElem.remove();
      appendMessage("Network error communicating with CRM AI service.", "ai");
    } finally {
      chatInput.disabled = false;
      sendBtn.disabled = false;
      chatInput.focus();
    }
  };

  sendBtn.addEventListener("click", handleSend);
  chatInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  });

  // Prompt Suggestion Pills
  document.querySelectorAll(".prompt-pill").forEach((pill) => {
    pill.addEventListener("click", () => {
      chatInput.value = pill.getAttribute("data-prompt") || pill.textContent.trim();
      handleSend();
    });
  });
}

// Quick Stage Transition Helper for Kanban
function moveLeadStage(leadId, newStage, csrfToken) {
  fetch(`/client/leads/${leadId}/update-stage`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "X-CSRFToken": csrfToken,
    },
    body: JSON.stringify({ stage: newStage }),
  })
    .then((res) => res.json())
    .then((data) => {
      if (data.success) {
        window.location.reload();
      } else {
        alert("Failed to update pipeline stage: " + (data.error || "Unknown error"));
      }
    })
    .catch((err) => {
      console.error(err);
      alert("Error updating pipeline stage.");
    });
}

