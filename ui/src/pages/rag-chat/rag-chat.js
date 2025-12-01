/* RAG Chat UI5 components */
import "@ui5/webcomponents/dist/Label.js";
import "@ui5/webcomponents/dist/Panel.js";
import "@ui5/webcomponents/dist/TextArea.js";
import "@ui5/webcomponents/dist/Title.js";
import "@ui5/webcomponents/dist/MessageStrip.js";
import "@ui5/webcomponents/dist/Link.js";

import { apiService } from "../../services/api.js";

// Chat history storage
let chatHistory = [];

export default function initRagChatPage() {
  console.log("RAG Chat page initialized");

  // Get DOM elements
  const askButton = document.getElementById("ask-button");
  const clearChatButton = document.getElementById("clear-chat-button");
  const questionInput = document.getElementById("question-input");
  const chatMessagesContainer = document.getElementById("chat-messages");

  // Initialize event listeners
  if (askButton) {
    askButton.addEventListener("click", handleAskQuestion);
  }

  if (clearChatButton) {
    clearChatButton.addEventListener("click", handleClearChat);
  }

  // Enter key to ask question
  if (questionInput) {
    questionInput.addEventListener("keydown", (e) => {
      if (e.ctrlKey && e.key === "Enter") {
        e.preventDefault();
        handleAskQuestion();
      }
    });
  }

  // Quick question buttons
  setupQuickQuestionButtons();
}

function setupQuickQuestionButtons() {
  const quickQuestionBtns = document.querySelectorAll(".quick-question-btn");
  quickQuestionBtns.forEach(btn => {
    btn.addEventListener("click", () => {
      const question = btn.textContent.trim();
      const questionInput = document.getElementById("question-input");
      questionInput.value = question;
      handleAskQuestion();
    });
  });
}

async function handleAskQuestion() {
  const questionInput = document.getElementById("question-input");
  const askButton = document.getElementById("ask-button");
  const chatMessagesContainer = document.getElementById("chat-messages");

  const question = questionInput.value.trim();

  if (!question) {
    showMessage("Please enter a question.", "Warning");
    return;
  }

  // Remove welcome message if present
  const welcomeMessage = chatMessagesContainer.querySelector(".welcome-message");
  if (welcomeMessage) {
    welcomeMessage.remove();
  }

  // Show loading state
  askButton.loading = true;
  askButton.disabled = true;

  try {
    // Add user question to chat
    addMessageToChat("user", question);

    // Clear input immediately
    questionInput.value = "";

    // Show loading indicator
    showLoadingIndicator();

    // Prepare history (last 6 messages = 3 exchanges)
    const historyToSend = chatHistory.slice(-6).map(msg => ({
      role: msg.role,
      content: msg.content
    }));

    // Call API with history
    const response = await apiService.ragAskQuestion(question, historyToSend);

    // Remove loading indicator
    removeLoadingIndicator();

    // Add assistant response to chat
    addMessageToChat("assistant", response.answer, response.sources);

    // Scroll to bottom
    scrollToBottom();

  } catch (error) {
    console.error("Error asking question:", error);
    removeLoadingIndicator();
    addMessageToChat("error", `Error: ${error.message}`);
    scrollToBottom();
  } finally {
    askButton.loading = false;
    askButton.disabled = false;
    questionInput.focus();
  }
}

function addMessageToChat(role, content, sources = null) {
  const chatMessagesContainer = document.getElementById("chat-messages");

  // Create message object
  const message = { role, content, sources, timestamp: new Date() };
  chatHistory.push(message);

  // Create message element
  const messageDiv = document.createElement("div");
  messageDiv.className = `message ${role}`;

  // Message avatar
  const avatarDiv = document.createElement("div");
  avatarDiv.className = "message-avatar";
  
  if (role === "user") {
    avatarDiv.textContent = "👤";
  } else if (role === "error") {
    avatarDiv.textContent = "❌";
  } else {
    // Assistant - use Discount Tire image
    const img = document.createElement("img");
    img.src = "/images/discount.png";
    img.alt = "Discount Tire";
    avatarDiv.appendChild(img);
  }
  
  messageDiv.appendChild(avatarDiv);

  // Message content wrapper
  const contentWrapper = document.createElement("div");
  contentWrapper.className = "message-content";

  // Message bubble
  const bubbleDiv = document.createElement("div");
  bubbleDiv.className = "message-bubble";
  
  // Format content if it's from assistant (parse markdown-style formatting)
  if (role === "assistant") {
    bubbleDiv.innerHTML = formatAssistantMessage(content);
  } else {
    bubbleDiv.textContent = content;
  }
  
  contentWrapper.appendChild(bubbleDiv);

  // Message time
  const timeDiv = document.createElement("div");
  timeDiv.className = "message-time";
  timeDiv.textContent = formatTime(message.timestamp);
  contentWrapper.appendChild(timeDiv);

  // Sources (if available)
  if (sources && sources.length > 0) {
    const sourcesDiv = createSourcesElement(sources);
    contentWrapper.appendChild(sourcesDiv);
  }

  messageDiv.appendChild(contentWrapper);
  chatMessagesContainer.appendChild(messageDiv);
}

function createSourcesElement(sources) {
  const sourcesDiv = document.createElement("div");
  sourcesDiv.className = "message-sources";

  const sourcesHeader = document.createElement("div");
  sourcesHeader.className = "sources-header";
  sourcesHeader.textContent = `📚 Sources (${sources.length})`;
  sourcesDiv.appendChild(sourcesHeader);

  sources.forEach((source, index) => {
    const sourceItem = document.createElement("div");
    sourceItem.className = "source-item";

    const sourceHeader = document.createElement("div");
    sourceHeader.className = "source-header";
    sourceHeader.innerHTML = `${index + 1}. ${source.filename} <span class="source-similarity">(similarity: ${source.similarity})</span>`;
    sourceItem.appendChild(sourceHeader);

    const sourcePreview = document.createElement("div");
    sourcePreview.className = "source-preview";
    sourcePreview.textContent = source.text_preview;
    sourceItem.appendChild(sourcePreview);

    // Download link if available
    if (source.download_path) {
      const downloadLink = document.createElement("ui5-link");
      downloadLink.className = "source-download";
      downloadLink.textContent = "📥 Download Document";
      downloadLink.addEventListener("click", () => handleDownloadDocument(source.filename));
      sourceItem.appendChild(downloadLink);
    }

    sourcesDiv.appendChild(sourceItem);
  });

  return sourcesDiv;
}

function showLoadingIndicator() {
  const chatMessagesContainer = document.getElementById("chat-messages");

  const loadingDiv = document.createElement("div");
  loadingDiv.className = "loading-indicator";
  loadingDiv.id = "loading-indicator";

  const avatarDiv = document.createElement("div");
  avatarDiv.className = "message-avatar";
  
  // Use Discount Tire image
  const img = document.createElement("img");
  img.src = "/images/discount.png";
  img.alt = "Discount Tire";
  avatarDiv.appendChild(img);
  
  loadingDiv.appendChild(avatarDiv);

  const bubbleDiv = document.createElement("div");
  bubbleDiv.className = "loading-bubble";
  
  for (let i = 0; i < 3; i++) {
    const dot = document.createElement("div");
    dot.className = "loading-dot";
    bubbleDiv.appendChild(dot);
  }

  loadingDiv.appendChild(bubbleDiv);
  chatMessagesContainer.appendChild(loadingDiv);
  scrollToBottom();
}

function removeLoadingIndicator() {
  const loadingIndicator = document.getElementById("loading-indicator");
  if (loadingIndicator) {
    loadingIndicator.remove();
  }
}

function handleClearChat() {
  const chatMessagesContainer = document.getElementById("chat-messages");
  chatHistory = [];
  
  // Restore welcome message
  chatMessagesContainer.innerHTML = `
    <div class="welcome-message">
      <div class="bot-avatar-large">
        <img src="/images/discount.png" alt="Discount Tire">
      </div>
      <ui5-title level="H4" style="margin: 0.5rem 0">Welcome to SHOP FAQ Assistant!</ui5-title>
      <ui5-label style="color: #666; text-align: center; display: block; margin-top: 0.5rem">
        I can help you with questions about SHOP special orders, returns, BOPIS, inventory management, and more.
      </ui5-label>
      <div class="quick-questions">
        <ui5-label style="font-weight: 600; display: block; margin: 1rem 0 0.5rem 0; color: #666">Quick questions to try:</ui5-label>
        <ui5-button class="quick-question-btn" design="Transparent">How do I create a special order?</ui5-button>
        <ui5-button class="quick-question-btn" design="Transparent">How do I process a return?</ui5-button>
        <ui5-button class="quick-question-btn" design="Transparent">What is BOPIS?</ui5-button>
      </div>
    </div>
  `;

  // Re-setup quick question buttons
  setupQuickQuestionButtons();
}

async function handleDownloadDocument(filename) {
  try {
    const blob = await apiService.ragDownloadDocument(filename);
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    window.URL.revokeObjectURL(url);
    document.body.removeChild(a);
  } catch (error) {
    console.error("Error downloading document:", error);
    showMessage(`Error downloading document: ${error.message}`, "Error");
  }
}

function scrollToBottom() {
  const chatMessagesContainer = document.getElementById("chat-messages");
  setTimeout(() => {
    chatMessagesContainer.scrollTop = chatMessagesContainer.scrollHeight;
  }, 100);
}

function formatTime(date) {
  const hours = date.getHours().toString().padStart(2, '0');
  const minutes = date.getMinutes().toString().padStart(2, '0');
  return `${hours}:${minutes}`;
}

function formatAssistantMessage(content) {
  // Escape HTML to prevent XSS
  const escapeHtml = (text) => {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
  };

  // Convert bullet points (• or -) to HTML list items
  let formatted = content.split('\n').map(line => {
    const trimmed = line.trim();
    
    // Check for bullet points
    if (trimmed.startsWith('•') || trimmed.match(/^[-*]\s/)) {
      const text = trimmed.replace(/^[•\-*]\s*/, '');
      return `<li>${escapeHtml(text)}</li>`;
    }
    
    // Check for references line
    if (trimmed.startsWith('📚')) {
      return `<div class="references-line">${escapeHtml(trimmed)}</div>`;
    }
    
    // Regular paragraph
    if (trimmed.length > 0) {
      return `<p>${escapeHtml(trimmed)}</p>`;
    }
    
    return '';
  }).join('');

  // Wrap consecutive <li> elements in <ul>
  formatted = formatted.replace(/(<li>.*?<\/li>)+/gs, match => {
    return `<ul class="bullet-list">${match}</ul>`;
  });

  return formatted;
}

function showMessage(message, type = "Information") {
  const messageStrip = document.createElement("ui5-message-strip");
  messageStrip.design = type;
  messageStrip.textContent = message;
  messageStrip.style.marginTop = "1rem";
  messageStrip.style.marginBottom = "1rem";

  const container = document.querySelector(".rag-chat-container");
  container.insertBefore(messageStrip, container.firstChild);

  setTimeout(() => {
    messageStrip.remove();
  }, 5000);
}
