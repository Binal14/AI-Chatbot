const form = document.querySelector("#chatForm");
const input = document.querySelector("#messageInput");
const messagesContainer = document.querySelector("#messages");
const messageTemplate = document.querySelector("#messageTemplate");
const sendButton = document.querySelector("#sendButton");
const clearButton = document.querySelector("#clearChat");
const roleInputs = document.querySelectorAll("input[name='assistantRole']");

const STORAGE_KEY = "ai-chatbot-messages";
const ROLE_STORAGE_KEY = "ai-chatbot-selected-role";

let messages = loadMessages();
let selectedRole = loadSelectedRole();

if (messages.length === 0) {
  messages = [
    {
      role: "assistant",
      content: "Hello. I am ready for your AI implementation.",
    },
  ];
}

setSelectedRole(selectedRole);
renderMessages();

form.addEventListener("submit", async (event) => {
  event.preventDefault();

  const content = input.value.trim();
  if (!content) {
    return;
  }

  addMessage("user", content);
  input.value = "";
  resizeInput();
  setPending(true);

  try {
    const response = await fetch("/api/chat", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ messages, selectedRole }),
    });

    const payload = await response.json();

    if (!response.ok) {
      throw new Error(payload.error || "Request failed.");
    }

    addMessage(payload.message.role, payload.message.content);
  } catch (error) {
    addMessage(
      "assistant",
      `Something went wrong: ${error.message || "Unable to reach the server."}`,
    );
  } finally {
    setPending(false);
    input.focus();
  }
});

input.addEventListener("input", resizeInput);

input.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    form.requestSubmit();
  }
});

clearButton?.addEventListener("click", () => {
  messages = [
    {
      role: "assistant",
      content: "Chat cleared. Send a message when you are ready.",
    },
  ];
  saveMessages();
  renderMessages();
  input.focus();
});

roleInputs.forEach((roleInput) => {
  roleInput.addEventListener("change", () => {
    selectedRole = roleInput.value;
    localStorage.setItem(ROLE_STORAGE_KEY, selectedRole);
  });
});

function addMessage(role, content) {
  messages.push({ role, content });
  saveMessages();
  renderMessages();
}

function renderMessages() {
  messagesContainer.innerHTML = "";

  for (const message of messages) {
    const node = messageTemplate.content.firstElementChild.cloneNode(true);
    const avatar = node.querySelector(".avatar");
    const role = node.querySelector(".message-role");
    const content = node.querySelector(".message-content");

    node.classList.add(message.role);
    avatar.textContent = message.role === "user" ? "You" : "AI";
    role.textContent = message.role === "user" ? "You" : "Assistant";
    content.textContent = message.content;

    messagesContainer.appendChild(node);
  }

  messagesContainer.scrollTop = messagesContainer.scrollHeight;
}

function resizeInput() {
  input.style.height = "auto";
  input.style.height = `${input.scrollHeight}px`;
}

function setPending(isPending) {
  sendButton.disabled = isPending;
  sendButton.textContent = isPending ? "Sending" : "Send";
}

function loadMessages() {
  try {
    const saved = JSON.parse(localStorage.getItem(STORAGE_KEY) || "[]");
    return Array.isArray(saved) ? saved : [];
  } catch {
    return [];
  }
}

function saveMessages() {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(messages));
}

function loadSelectedRole() {
  return localStorage.getItem(ROLE_STORAGE_KEY) || "teacher";
}

function setSelectedRole(role) {
  const roleInput = document.querySelector(
    `input[name='assistantRole'][value='${role}']`,
  );

  if (roleInput) {
    roleInput.checked = true;
    selectedRole = role;
  }
}
