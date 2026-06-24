// AI 知识库助手 - 前端逻辑

const chatHistory = document.getElementById('chat-history');
const messageInput = document.getElementById('message-input');
const sendBtn = document.getElementById('send-btn');
const finishBtn = document.getElementById('finish-btn');
const testWriteBtn = document.getElementById('test-write-btn');
const statusText = document.getElementById('status-text');
const resultModal = document.getElementById('result-modal');
const resultBody = document.getElementById('result-body');

let isProcessing = false;

// 初始化
async function init() {
    try {
        const response = await fetch('/api/history');
        const data = await response.json();
        if (data.success && data.messages.length > 0) {
            // 移除欢迎语
            chatHistory.innerHTML = '';
            data.messages.forEach(msg => {
                appendMessage(msg.role, msg.content);
            });
        }
    } catch (err) {
        console.error('加载历史失败:', err);
    }

    messageInput.focus();
}

// 追加消息到聊天区域
function appendMessage(role, content) {
    const welcome = chatHistory.querySelector('.welcome');
    if (welcome) {
        welcome.remove();
    }

    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${role}`;

    const avatar = document.createElement('div');
    avatar.className = 'message-avatar';
    avatar.textContent = role === 'user' ? '👤' : '🤖';

    const contentDiv = document.createElement('div');
    contentDiv.className = 'message-content';
    contentDiv.textContent = content;

    messageDiv.appendChild(avatar);
    messageDiv.appendChild(contentDiv);
    chatHistory.appendChild(messageDiv);

    scrollToBottom();
}

// 显示/隐藏输入状态
function setTyping(typing) {
    let typingDiv = chatHistory.querySelector('.typing-indicator');

    if (typing) {
        if (!typingDiv) {
            typingDiv = document.createElement('div');
            typingDiv.className = 'message ai typing-indicator';
            typingDiv.innerHTML = `
                <div class="message-avatar">🤖</div>
                <div class="typing">
                    <span></span>
                    <span></span>
                    <span></span>
                </div>
            `;
            chatHistory.appendChild(typingDiv);
            scrollToBottom();
        }
    } else {
        if (typingDiv) {
            typingDiv.remove();
        }
    }
}

function scrollToBottom() {
    chatHistory.scrollTop = chatHistory.scrollHeight;
}

function setProcessing(processing) {
    isProcessing = processing;
    sendBtn.disabled = processing;
    finishBtn.disabled = processing;
    messageInput.disabled = processing;
    statusText.textContent = processing ? 'AI 思考中...' : '就绪';
}

// 发送消息
async function sendMessage() {
    if (isProcessing) return;

    const content = messageInput.value.trim();
    if (!content) return;

    appendMessage('user', content);
    messageInput.value = '';
    setProcessing(true);
    setTyping(true);

    try {
        const response = await fetch('/api/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message: content })
        });
        const data = await response.json();

        setTyping(false);

        if (data.success) {
            appendMessage('ai', data.message);
        } else {
            appendMessage('ai', `出错了: ${data.error || '未知错误'}`);
        }
    } catch (err) {
        setTyping(false);
        appendMessage('ai', `请求失败: ${err.message}`);
    } finally {
        setProcessing(false);
        messageInput.focus();
    }
}

// 结束并整理
async function finishConversation() {
    if (isProcessing) return;

    if (!confirm('是否要结束对话并生成 Obsidian 笔记？')) {
        return;
    }

    setProcessing(true);
    statusText.textContent = '正在分析对话并生成笔记...';

    try {
        const response = await fetch('/api/finish', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' }
        });
        const data = await response.json();

        if (data.success) {
            showResults(data.results);
            // 清空聊天显示
            chatHistory.innerHTML = `
                <div class="welcome">
                    <h2>对话已整理</h2>
                    <p>新的笔记已生成到 Inbox 文件夹。</p>
                    <p>你可以开始新的对话。</p>
                </div>
            `;
        } else {
            alert(`整理失败: ${data.error || '未知错误'}`);
        }
    } catch (err) {
        alert(`请求失败: ${err.message}`);
    } finally {
        setProcessing(false);
        statusText.textContent = '就绪';
    }
}

// 显示结果弹窗
function showResults(results) {
    if (!results || results.length === 0) {
        resultBody.innerHTML = '<p>没有生成任何笔记。</p>';
        resultModal.classList.remove('hidden');
        return;
    }

    const html = results.map(r => {
        if (r.error) {
            return `
                <div class="result-item error">
                    <strong>❌ ${escapeHtml(r.title || '未命名')}</strong>
                    <p>${escapeHtml(r.error)}</p>
                </div>
            `;
        }

        const statusText = r.status === 'created' ? '新建笔记' : '追加到已有笔记';
        const tags = r.tags ? r.tags.join(', ') : '';
        const related = r.related_notes ? r.related_notes.join(', ') : '';
        const note = r.note ? `<p class="hint">说明: ${escapeHtml(r.note)}</p>` : '';

        return `
            <div class="result-item success">
                <strong>✅ ${escapeHtml(statusText)}: ${escapeHtml(r.title)}</strong>
                <p>文件: ${escapeHtml(r.path || '')}</p>
                ${tags ? `<p>标签: ${escapeHtml(tags)}</p>` : ''}
                ${related ? `<p>关联: ${escapeHtml(related)}</p>` : ''}
                ${note}
            </div>
        `;
    }).join('');

    resultBody.innerHTML = html;
    resultModal.classList.remove('hidden');
}

function closeModal() {
    resultModal.classList.add('hidden');
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// 事件绑定
sendBtn.addEventListener('click', sendMessage);

finishBtn.addEventListener('click', finishConversation);

testWriteBtn.addEventListener('click', async () => {
    if (isProcessing) return;
    if (!confirm('我要写一个测试文件到你的 Inbox 文件夹，确认吗？')) return;

    setProcessing(true);
    statusText.textContent = '正在测试写入...';

    try {
        const response = await fetch('/api/test-write', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' }
        });
        const data = await response.json();

        if (data.success) {
            alert(`测试写入成功！\n文件路径: ${data.path}\n\n请去 Obsidian 的 Inbox 文件夹查看。`);
        } else {
            alert(`测试写入失败: ${data.error || '未知错误'}`);
        }
    } catch (err) {
        alert(`请求失败: ${err.message}`);
    } finally {
        setProcessing(false);
        statusText.textContent = '就绪';
    }
});

messageInput.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        sendMessage();
    }
});

// 初始化
init();
