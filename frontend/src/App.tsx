import { useState, useRef, useEffect, FormEvent } from 'react';
import { Message } from './types';
import { streamChat, chatSync } from './api';
import { useLocalStorage } from './hooks/useLocalStorage';

function App() {
  const [messages, setMessages] = useLocalStorage<Message[]>('chat-history', []);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [useStreaming, setUseStreaming] = useLocalStorage<boolean>('use-streaming', true);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);

  // Auto-scroll to bottom when messages change
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  // Focus input on load
  useEffect(() => {
    inputRef.current?.focus();
  }, []);

  const generateId = () => Math.random().toString(36).substring(2, 15);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    if (!input.trim() || isLoading) return;

    const userMessage: Message = {
      id: generateId(),
      role: 'user',
      content: input.trim(),
      timestamp: Date.now(),
    };

    setMessages((prev) => [...prev, userMessage]);
    setInput('');
    setIsLoading(true);

    // Create assistant message placeholder
    const assistantMessage: Message = {
      id: generateId(),
      role: 'assistant',
      content: '',
      timestamp: Date.now(),
    };

    setMessages((prev) => [...prev, assistantMessage]);

    try {
      // Prepare messages for API (exclude ids and timestamps)
      const apiMessages = [...messages, userMessage].map((m) => ({
        role: m.role,
        content: m.content,
      }));

      if (useStreaming) {
        // Streaming mode - shows words one by one
        for await (const chunk of streamChat({ messages: apiMessages })) {
          setMessages((prev) => {
            const updated = [...prev];
            const lastIndex = updated.length - 1;
            const lastMsg = updated[lastIndex];
            if (lastMsg && lastMsg.role === 'assistant') {
              updated[lastIndex] = {
                ...lastMsg,
                content: lastMsg.content + chunk,
              };
            }
            return updated;
          });
        }
      } else {
        // Non-streaming mode - waits for full response
        const content = await chatSync({ messages: apiMessages });
        setMessages((prev) => {
          const updated = [...prev];
          const lastIndex = updated.length - 1;
          const lastMsg = updated[lastIndex];
          if (lastMsg && lastMsg.role === 'assistant') {
            updated[lastIndex] = {
              ...lastMsg,
              content: content,
            };
          }
          return updated;
        });
      }
    } catch (error) {
      console.error('Error:', error);
      setMessages((prev) => {
        const updated = [...prev];
        const lastIndex = updated.length - 1;
        const lastMsg = updated[lastIndex];
        if (lastMsg && lastMsg.role === 'assistant') {
          updated[lastIndex] = {
            ...lastMsg,
            content: '❌ Error: Failed to get response. Make sure Ollama is running.',
          };
        }
        return updated;
      });
    } finally {
      setIsLoading(false);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit(e);
    }
  };

  const clearHistory = () => {
    setMessages([]);
  };

  return (
    <div className="app">
      <header className="header">
        <h1>🤖 Local AI Chat</h1>
        <div className="header-controls">
          <button 
            onClick={() => setUseStreaming(!useStreaming)} 
            className={`toggle-btn ${useStreaming ? 'active' : ''}`}
            title={useStreaming ? 'Streaming ON (slower, live)' : 'Streaming OFF (faster)'}
          >
            {useStreaming ? '⚡ Stream' : '📦 Batch'}
          </button>
          <button onClick={clearHistory} className="clear-btn" title="Clear chat history">
            🗑️ Clear
          </button>
        </div>
      </header>

      <main className="chat-container">
        {messages.length === 0 ? (
          <div className="empty-state">
            <p>👋 Hello! Start a conversation with your local AI.</p>
            <p className="hint">Powered by Ollama + Llama 3</p>
          </div>
        ) : (
          <div className="messages">
            {messages.map((message) => (
              <div key={message.id} className={`message ${message.role}`}>
                <div className="message-avatar">
                  {message.role === 'user' ? '👤' : '🤖'}
                </div>
                <div className="message-content">
                  <pre>{message.content}</pre>
                </div>
              </div>
            ))}
            <div ref={messagesEndRef} />
          </div>
        )}
      </main>

      <footer className="input-container">
        <form onSubmit={handleSubmit}>
          <textarea
            ref={inputRef}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Type your message... (Enter to send, Shift+Enter for new line)"
            disabled={isLoading}
            rows={2}
          />
          <button type="submit" disabled={isLoading || !input.trim()}>
            {isLoading ? '⏳' : '📤'}
          </button>
        </form>
      </footer>
    </div>
  );
}

export default App;
