import '@testing-library/jest-dom';

// jsdom has no layout engine, so it doesn't implement scrollIntoView; the chat
// calls it to follow new messages.
if (!Element.prototype.scrollIntoView) {
  Element.prototype.scrollIntoView = () => {};
}
