// EduGraph AI Assistant
(function() {
  const toggleBtn = document.getElementById("ai-toggle-btn");
  const closeBtn = document.getElementById("ai-close-btn");
  const chatPanel = document.getElementById("ai-chat-panel");
  const chatMessages = document.getElementById("ai-chat-messages");
  const chatForm = document.getElementById("ai-chat-form");
  const chatInput = document.getElementById("ai-chat-input");
  const sendBtn = document.getElementById("ai-send-btn");
  const badge = document.getElementById("ai-badge");
  
  if (!toggleBtn || !chatPanel) return;
  
  let conversationHistory = [];
  let isOpen = false;

  function setChatOpen(open) {
    isOpen = open;
    chatPanel.hidden = !isOpen;

    const toggleIcon = toggleBtn.querySelector(".ai-avatar i");
    if (toggleIcon) toggleIcon.className = isOpen ? "bi bi-x-lg" : "bi bi-robot";
    toggleBtn.setAttribute("aria-expanded", String(isOpen));
    toggleBtn.setAttribute("aria-label", isOpen ? "Tutup EduGraph Assistant" : "Buka EduGraph Assistant");

    if (isOpen) {
      if (chatInput) chatInput.focus();
      if (badge) badge.hidden = true;
    }
  }
  
  // Toggle chat panel
  toggleBtn.addEventListener("click", () => {
    setChatOpen(!isOpen);
  });
  
  closeBtn.addEventListener("click", () => {
    setChatOpen(false);
  });
  
  // Quick action buttons
  document.querySelectorAll(".ai-quick-btn").forEach(btn => {
    btn.addEventListener("click", () => {
      const message = btn.dataset.message;
      if (message) {
        chatInput.value = message;
        chatForm.dispatchEvent(new Event("submit"));
      }
    });
  });
  
  // Send message
  chatForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    
    const userMessage = chatInput.value.trim();
    if (!userMessage) return;
    
    // Add user message to chat
    addMessage(userMessage, "user");
    chatInput.value = "";
    
    // Show loading
    const loadingId = addLoadingMessage();
    
    // Disable input
    chatInput.disabled = true;
    sendBtn.disabled = true;
    
    try {
      const response = await fetch("/api/chat", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          message: userMessage,
          history: conversationHistory,
        }),
      });
      
      // Remove loading
      removeMessage(loadingId);
      
      if (!response.ok) {
        const error = await response.json();
        addMessage(
          error.error || "Maaf, terjadi kesalahan. Pastikan Ollama sudah berjalan dengan model Qwen.",
          "error"
        );
        return;
      }
      
      const data = await response.json();
      
      // Add assistant response
      addMessage(data.response, "assistant");
      
      // Update conversation history
      conversationHistory.push(
        { role: "user", content: userMessage },
        { role: "assistant", content: data.response }
      );
      
      // Keep only last 10 messages (5 exchanges)
      if (conversationHistory.length > 10) {
        conversationHistory = conversationHistory.slice(-10);
      }
      
    } catch (error) {
      removeMessage(loadingId);
      addMessage(
        "Tidak dapat terhubung ke AI Assistant. Pastikan Ollama berjalan di http://localhost:11434 dengan model Qwen.",
        "error"
      );
    } finally {
      chatInput.disabled = false;
      sendBtn.disabled = false;
      chatInput.focus();
    }
  });
  
  function addMessage(content, role) {
    const messageEl = document.createElement("div");
    messageEl.className = `ai-message ai-message-${role}`;
    
    if (role === "assistant" || role === "error") {
      const avatar = document.createElement("div");
      avatar.className = "ai-message-avatar";
      avatar.innerHTML = role === "error" 
        ? '<i class="bi bi-exclamation-triangle"></i>' 
        : '<i class="bi bi-robot"></i>';
      messageEl.appendChild(avatar);
    }
    
    const bubble = document.createElement("div");
    bubble.className = "ai-message-bubble";
    
    // Convert markdown-like formatting to HTML
    const formattedContent = formatMessage(content);
    bubble.innerHTML = formattedContent;
    
    messageEl.appendChild(bubble);
    chatMessages.appendChild(messageEl);
    
    // Scroll to bottom
    chatMessages.scrollTop = chatMessages.scrollHeight;
    
    return messageEl.id = `msg-${Date.now()}`;
  }
  
  function addLoadingMessage() {
    const messageEl = document.createElement("div");
    const loadingId = `loading-${Date.now()}`;
    messageEl.id = loadingId;
    messageEl.className = "ai-message ai-message-assistant";
    
    const avatar = document.createElement("div");
    avatar.className = "ai-message-avatar";
    avatar.innerHTML = '<i class="bi bi-robot"></i>';
    messageEl.appendChild(avatar);
    
    const bubble = document.createElement("div");
    bubble.className = "ai-message-bubble ai-loading";
    bubble.innerHTML = '<div class="ai-loading-dots"><span></span><span></span><span></span></div>';
    
    messageEl.appendChild(bubble);
    chatMessages.appendChild(messageEl);
    chatMessages.scrollTop = chatMessages.scrollHeight;
    
    return loadingId;
  }
  
  function removeMessage(id) {
    const el = document.getElementById(id);
    if (el) el.remove();
  }
  
  function formatMessage(text) {
    // Simple formatting: convert **bold**, bullet points, numbered lists
    let formatted = text
      .replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>")
      .replace(/\n- /g, "\n• ")
      .replace(/\n(\d+)\. /g, "\n$1. ");
    
    // Convert line breaks to <br> but preserve structure
    formatted = formatted
      .split("\n\n")
      .map(para => {
        if (para.trim().startsWith("•") || para.trim().match(/^\d+\./)) {
          // List items
          const items = para.split("\n").filter(line => line.trim());
          return "<ul>" + items.map(item => `<li>${item.replace(/^[•\d+\.]\s*/, "")}</li>`).join("") + "</ul>";
        }
        return `<p>${para.replace(/\n/g, "<br>")}</p>`;
      })
      .join("");
    
    return formatted;
  }
  
})();
