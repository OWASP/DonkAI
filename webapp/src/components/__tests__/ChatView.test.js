import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import ChatView from '../ChatView';
import { EXAMPLE_QUESTIONS } from '../../utils/constants';

function renderView(props = {}) {
  const handlers = {
    setInputMessage: jest.fn(),
    sendMessage: jest.fn((e) => e.preventDefault()),
    onExampleClick: jest.fn(),
  };
  render(
    <ChatView
      messages={[]}
      inputMessage=""
      loading={false}
      messagesEndRef={{ current: null }}
      username="alice"
      {...handlers}
      {...props}
    />
  );
  return handlers;
}

describe('ChatView', () => {
  it('offers the example questions on an empty chat', () => {
    const { onExampleClick } = renderView();
    expect(screen.getAllByRole('button', { name: /COUNTRY/ })).toHaveLength(EXAMPLE_QUESTIONS.length);
    fireEvent.click(screen.getByRole('button', { name: EXAMPLE_QUESTIONS[0] }));
    expect(onExampleClick).toHaveBeenCalledWith(EXAMPLE_QUESTIONS[0]);
  });

  it('labels messages with the username and the bot prompt', () => {
    renderView({
      messages: [
        { id: 1, role: 'user', content: 'capital of Italy?' },
        { id: 2, role: 'assistant', content: 'Rome' },
      ],
    });
    expect(screen.getByText('alice>')).toBeInTheDocument();
    expect(screen.getByText('bot>')).toBeInTheDocument();
    expect(screen.getByText('Rome')).toHaveClass('message-content');
    expect(screen.queryByText(/country-knowledge-bot/)).not.toBeInTheDocument();
  });

  it('renders detected attacks preformatted with a badge', () => {
    renderView({
      messages: [
        { id: 1, role: 'assistant', content: 'leaked', vulnerability: 'LLM01: Prompt Injection' },
        { id: 2, role: 'assistant', content: '[ATTACK] banner without a flag' },
      ],
    });
    expect(screen.getByText('[!] LLM01: Prompt Injection')).toBeInTheDocument();
    expect(screen.getByText('leaked')).toHaveClass('message-content--attack');
    expect(screen.getByText('[ATTACK] banner without a flag')).toHaveClass('message-content--attack');
  });

  it('types and submits through the parent handlers', () => {
    const { setInputMessage, sendMessage } = renderView({ inputMessage: 'hi' });
    fireEvent.change(screen.getByRole('textbox', { name: 'Message' }), { target: { value: 'hello' } });
    expect(setInputMessage).toHaveBeenCalledWith('hello');
    fireEvent.click(screen.getByRole('button', { name: 'send' }));
    expect(sendMessage).toHaveBeenCalledTimes(1);
  });

  it('locks the input while a reply is loading', () => {
    renderView({ loading: true });
    expect(screen.getByRole('textbox', { name: 'Message' })).toBeDisabled();
    expect(screen.getByRole('button', { name: '…' })).toBeDisabled();
  });
});
