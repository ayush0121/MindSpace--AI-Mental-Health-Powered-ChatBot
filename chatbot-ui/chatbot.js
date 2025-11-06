// ===================================
// MindSpace Chat Client
// ===================================

const API_URL = 'https://mindspace-ai-mental-health-powered.onrender.com/';
const CLEAR_SESSION_URL = 'https://mindspace-ai-mental-health-powered.onrender.com/clear_session';

// Generate unique session ID
function generateSessionId() {
    return 'session-' + Math.random().toString(36).substr(2, 9) + '-' + Date.now().toString(36);
}

// Global state
const sessionId = generateSessionId();
let isTyping = false;

// DOM Elements - Will be initialized after DOM loads
let chatArea;
let userInput;
let sendBtn;
let statusEl;
let sessionIdEl;
let typingIndicator;
let clearChatBtn;

// Initialize
function init() {
    // Get DOM elements
    chatArea = document.getElementById('chatArea');
    userInput = document.getElementById('userInput');
    sendBtn = document.getElementById('sendBtn');
    statusEl = document.getElementById('status');
    sessionIdEl = document.getElementById('sessionId');
    typingIndicator = document.getElementById('typingIndicator');
    clearChatBtn = document.getElementById('clearChatBtn');
    
    // Verify all elements exist
    if (!chatArea || !userInput || !sendBtn || !statusEl || !sessionIdEl || !typingIndicator || !clearChatBtn) {
        console.error('Error: Required DOM elements not found');
        return;
    }
    
    // Set session ID
    sessionIdEl.textContent = sessionId;
    
    // Show welcome message
    showWelcomeMessage();
    
    // Event listeners
    sendBtn.addEventListener('click', handleSendMessage);
    userInput.addEventListener('keydown', handleKeyPress);
    userInput.addEventListener('input', autoResizeTextarea);
    clearChatBtn.addEventListener('click', handleClearChat);
    
    // Focus input
    userInput.focus();
    
    console.log('MindSpace initialized successfully');
}

// Welcome message
function showWelcomeMessage() {
    const welcomeHTML = `
        <div class="welcome-message">
            <div class="icon">
                <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/>
                    <circle cx="12" cy="7" r="4"/>
                </svg>
            </div>
            <h3>Welcome to MindSpace</h3>
            <p>I'm here to listen and support you. Feel free to share what's on your mind.</p>
            <p style="margin-top: 12px; font-size: 12px; color: #94a3b8;">
                <strong>In crisis?</strong> Please contact emergency services or a crisis hotline immediately.
            </p>
        </div>
    `;
    chatArea.innerHTML = welcomeHTML;
}

// Create message element
function createMessageElement(sender, text, isCrisis = false) {
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${sender}-message`;
    
    const currentTime = new Date().toLocaleTimeString('en-US', { 
        hour: '2-digit', 
        minute: '2-digit' 
    });
    
    if (sender === 'bot') {
        messageDiv.innerHTML = `
            <div class="message-avatar">AI</div>
            <div class="message-content">
                <div class="message-bubble ${isCrisis ? 'crisis-alert' : ''}">${escapeHtml(text)}</div>
                <div class="message-time">${currentTime}</div>
            </div>
        `;
    } else {
        messageDiv.innerHTML = `
            <div class="message-content">
                <div class="message-bubble">${escapeHtml(text)}</div>
                <div class="message-time">${currentTime}</div>
            </div>
            <div class="message-avatar">You</div>
        `;
    }
    
    return messageDiv;
}

// Append message to chat
function appendMessage(sender, text, isCrisis = false) {
    // Remove welcome message if exists
    const welcomeMsg = chatArea.querySelector('.welcome-message');
    if (welcomeMsg) {
        welcomeMsg.remove();
    }
    
    const messageEl = createMessageElement(sender, text, isCrisis);
    chatArea.appendChild(messageEl);
    
    // Smooth scroll to bottom
    setTimeout(() => {
        chatArea.scrollTo({
            top: chatArea.scrollHeight,
            behavior: 'smooth'
        });
    }, 100);
}

// Show typing indicator
function showTypingIndicator() {
    typingIndicator.classList.remove('hidden');
    isTyping = true;
    
    // Scroll to show typing indicator
    setTimeout(() => {
        const chatBody = typingIndicator.closest('.chat-body');
        chatBody.scrollTo({
            top: chatBody.scrollHeight,
            behavior: 'smooth'
        });
    }, 100);
}

// Hide typing indicator
function hideTypingIndicator() {
    typingIndicator.classList.add('hidden');
    isTyping = false;
}

// Update status
function updateStatus(status, type = 'ready') {
    statusEl.textContent = status;
    statusEl.className = `session-status status-${type}`;
}

// Send message
async function handleSendMessage() {
    const text = userInput.value.trim();
    
    if (!text || isTyping) {
        console.log('Cannot send: empty message or already typing');
        return;
    }
    
    console.log('Sending message:', text);
    
    // Append user message
    appendMessage('user', text);
    
    // Clear input
    userInput.value = '';
    autoResizeTextarea();
    
    // Update UI
    updateStatus('Thinking...', 'thinking');
    sendBtn.disabled = true;
    showTypingIndicator();
    
    try {
        const response = await fetch(API_URL, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                session_id: sessionId,
                query: text
            })
        });
        
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        const data = await response.json();
        console.log('Response received:', data);
        
        // Simulate typing delay for more natural feel
        await new Promise(resolve => setTimeout(resolve, 800));
        
        hideTypingIndicator();
        appendMessage('bot', data.response || 'I apologize, but I could not generate a response.', data.is_crisis);
        updateStatus('Ready', 'ready');
        
    } catch (error) {
        console.error('Error:', error);
        hideTypingIndicator();
        appendMessage('bot', 'I apologize, but I\'m having trouble connecting right now. Please try again in a moment.');
        updateStatus('Connection error', 'error');
    } finally {
        sendBtn.disabled = false;
        userInput.focus();
    }
}

// Handle keyboard shortcuts
function handleKeyPress(event) {
    // Enter without Shift = Send
    if (event.key === 'Enter' && !event.shiftKey) {
        event.preventDefault();
        console.log('Enter key pressed - sending message');
        handleSendMessage();
    }
    // Shift + Enter = New line (default behavior)
}

// Auto-resize textarea
function autoResizeTextarea() {
    userInput.style.height = 'auto';
    userInput.style.height = Math.min(userInput.scrollHeight, 120) + 'px';
}

// Clear chat conversation
async function handleClearChat() {
    if (!confirm('Are you sure you want to clear this conversation?')) {
        return;
    }
    
    try {
        // Call backend to clear session
        await fetch(`${CLEAR_SESSION_URL}/${sessionId}`, {
            method: 'GET'
        });
        
        // Clear UI
        chatArea.innerHTML = '';
        showWelcomeMessage();
        updateStatus('Ready', 'ready');
        userInput.value = '';
        autoResizeTextarea();
        
        console.log('Chat cleared successfully');
        
    } catch (error) {
        console.error('Error clearing chat:', error);
        alert('Failed to clear chat. Please refresh the page.');
    }
}

// Escape HTML to prevent XSS
function escapeHtml(text) {
    const map = {
        '&': '&amp;',
        '<': '&lt;',
        '>': '&gt;',
        '"': '&quot;',
        "'": '&#039;'
    };
    return text.replace(/[&<>"']/g, m => map[m]);
}

// Initialize app when DOM is ready
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
} else {
    init();
}
