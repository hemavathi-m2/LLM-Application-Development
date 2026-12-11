
const API_URL = "http://127.0.0.1:8000";

let currentSessionId = null;

const apiKeyInput = document.getElementById("apiKey");
const saveKeyBtn = document.getElementById("saveKeyBtn");
const newSessionBtn = document.getElementById("newSessionBtn");
const sessionList = document.getElementById("sessionList");
const messages = document.getElementById("messages");
const messageInput = document.getElementById("messageInput");
const sendBtn = document.getElementById("sendBtn");
const status = document.getElementById("status");

apiKeyInput.value = sessionStorage.getItem("apiKey") || "";

function getHeaders() {
    return {
        "x-api-key": sessionStorage.getItem("apiKey"),
        "Content-Type": "application/json"
    };
}

saveKeyBtn.addEventListener("click", () => {
    const key = apiKeyInput.value.trim();

    if (!key) {
        status.textContent = "Please enter your API key.";
        return;
    }

    sessionStorage.setItem("apiKey", key);
    status.textContent = "API key saved.";
    loadSessions();
});

function addMessage(role, content) {
    const message = document.createElement("div");

    message.className = role === "user"
        ? "message user-message"
        : "message assistant-message";

    message.textContent = content;
    messages.appendChild(message);
    messages.scrollTop = messages.scrollHeight;

    return message;
}

async function loadSessions() {
    try {
        const response = await fetch(`${API_URL}/sessions`, {
            headers: getHeaders()
        });

        if (!response.ok) {
            throw new Error("Unable to load sessions.");
        }

        const data = await response.json();

        sessionList.innerHTML = "";

        data.forEach(session => {
            const item = document.createElement("div");

            item.className = "session-item";
            item.textContent = `Session ${session.id}`;

            item.addEventListener("click", () => {
                openSession(session.id);
            });

            sessionList.appendChild(item);
        });

    } catch (error) {
        status.textContent = error.message;
    }
}

async function createSession() {
    try {
        const response = await fetch(`${API_URL}/sessions`, {
            method: "POST",
            headers: getHeaders()
        });

        if (!response.ok) {
            throw new Error("Unable to create session.");
        }

        const data = await response.json();

        await loadSessions();
        await openSession(data.session_id);

    } catch (error) {
        status.textContent = error.message;
    }
}

async function openSession(sessionId) {
    currentSessionId = sessionId;
    messages.innerHTML = "";
    status.textContent = "Loading previous messages...";

    try {
        const response = await fetch(
            `${API_URL}/sessions/${sessionId}/messages`,
            {
                headers: getHeaders()
            }
        );

        if (!response.ok) {
            throw new Error("Unable to load messages.");
        }

        const data = await response.json();

        data.forEach(item => {
            addMessage(item.role, item.content);
        });

        status.textContent = `Session ${sessionId} opened.`;

    } catch (error) {
        status.textContent = error.message;
    }
}

async function sendMessage() {
    const message = messageInput.value.trim();

    if (!message || !currentSessionId) {
        status.textContent = "Create or select a session first.";
        return;
    }

    addMessage("user", message);
    messageInput.value = "";
    sendBtn.disabled = true;
    status.textContent = "Loading response...";

    const assistantMessage = addMessage("assistant", "");

    try {
        const response = await fetch(
            `${API_URL}/sessions/${currentSessionId}/chat?message=${encodeURIComponent(message)}`,
            {
                method: "POST",
                headers: getHeaders()
            }
        );

        if (response.status === 429) {
            throw new Error("Rate limit exceeded. Please try again later.");
        }

        if (!response.ok) {
            throw new Error("Unable to get response from server.");
        }

        const reader = response.body.getReader();
        const decoder = new TextDecoder();

        while (true) {
            const { value, done } = await reader.read();

            if (done) {
                break;
            }

            assistantMessage.textContent += decoder.decode(value, {
                stream: true
            });

            messages.scrollTop = messages.scrollHeight;
        }

        assistantMessage.textContent += decoder.decode();
        status.textContent = "Response completed.";

    } catch (error) {
        assistantMessage.textContent = "Error: " + error.message;
        status.textContent = error.message;

    } finally {
        sendBtn.disabled = false;
    }
}

newSessionBtn.addEventListener("click", createSession);
sendBtn.addEventListener("click", sendMessage);

messageInput.addEventListener("keydown", event => {
    if (event.key === "Enter") {
        sendMessage();
    }
});

if (sessionStorage.getItem("apiKey")) {
    loadSessions();
}