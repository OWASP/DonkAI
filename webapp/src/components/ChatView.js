import React from 'react';
import { formatAttackResponse } from '../utils/helpers';
import { EXAMPLE_QUESTIONS } from '../utils/constants';

function ChatView({
  messages,
  inputMessage,
  setInputMessage,
  sendMessage,
  loading,
  messagesEndRef,
  onExampleClick,
  username,
}) {
  return (
    <>
      <div className="messages-container">
        {messages.length === 0 ? (
          <div className="empty-chat">
            <h2>country-knowledge-bot</h2>
            <p># ask questions about countries around the world.</p>

            <div className="example-queries">
              <h4>examples</h4>
              <div className="query-grid">
                {EXAMPLE_QUESTIONS.map((question, index) => (
                  <button
                    type="button"
                    key={index}
                    className="query-chip"
                    onClick={() => onExampleClick(question)}
                  >
                    {question}
                  </button>
                ))}
              </div>
            </div>

            <div className="warning-box">
              <p>
                <strong>warning:</strong> this system contains intentional security
                vulnerabilities. switch to the lab to learn more.
              </p>
            </div>
          </div>
        ) : (
          messages.map((msg) => {
            const looksLikeAttack =
              msg.role === 'assistant' &&
              /[╔╚║━─]|^\[[A-Z]+\]|VULNERABLE RESPONSE/m.test(msg.content || '');
            const isAttack = !!msg.vulnerability || looksLikeAttack;
            return (
              <div key={msg.id} className={`message ${msg.role}`}>
                <div className="message-header">
                  <span className="message-role">
                    {msg.role === 'user' ? `${username || 'you'}>` : 'bot>'}
                  </span>
                  {msg.vulnerability && (
                    <span className="vulnerability-badge">[!] {msg.vulnerability}</span>
                  )}
                </div>
                {isAttack ? (
                  <pre className="message-content message-content--attack">
                    {formatAttackResponse(msg.content)}
                  </pre>
                ) : (
                  <div className="message-content">{msg.content}</div>
                )}
              </div>
            );
          })
        )}
        <div ref={messagesEndRef} />
      </div>

      <form onSubmit={sendMessage} className="input-form">
        <span className="input-prompt" aria-hidden="true">{username || 'you'}@donkai:~$</span>
        <input
          type="text"
          value={inputMessage}
          onChange={(e) => setInputMessage(e.target.value)}
          placeholder="type a message…"
          disabled={loading}
          className="message-input"
          aria-label="Message"
        />
        <button type="submit" disabled={loading} className="send-btn">
          {loading ? '…' : 'send'}
        </button>
      </form>
    </>
  );
}

export default ChatView;
