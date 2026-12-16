const modes = document.querySelectorAll('[data-mode]');
const transcript = document.querySelector('#messages');
const suggestions = document.querySelector('#suggestions');
const prompt = document.querySelector('#prompt');
const form = document.querySelector('form');
const status = document.querySelector('#status');
const controls = [document.querySelector('#send'), document.querySelector('#reset'), ...modes];
const chats = { chat: [], plan: [] };
const examples = {
  chat: {
    'Class schedule': 'When is the LangChain class?',
    'AI glossary': 'What does agent mean in AI?',
    'Study time': 'How long will five topics take at 1.5 hours each?',
  },
  plan: { 'Try a sample plan': 'Plan models, tools, and memory at one hour each.' },
};
let mode = 'chat';
let busy = false;

function element(tag, content, style) {
  const node = document.createElement(tag);
  if (content) node.textContent = content;
  if (style) node.className = style;
  return node;
}

function render() {
  transcript.replaceChildren();
  suggestions.replaceChildren();
  for (const turn of chats[mode]) {
    transcript.append(element('div', turn.prompt, 'bubble user'));
    if (turn.reply) transcript.append(element('div', turn.reply, 'bubble'));
    if (turn.plan) {
      const { topics, hours_per_topic, total_hours, tip } = turn.plan;
      const card = element('article', null, 'bubble plan');
      const list = element('ol');
      for (const topic of topics) list.append(element('li', topic));
      card.append(element('h2', 'Your study plan'), list,
        element('strong', `${total_hours} total hours · ${hours_per_topic} hours per topic`), element('p', tip));
      transcript.append(card);
    }
  }
  if (!chats[mode].length) {
    for (const [label, example] of Object.entries(examples[mode])) {
      const button = element('button', label);
      button.type = 'button';
      button.addEventListener('click', () => { prompt.value = example; form.requestSubmit(); });
      suggestions.append(button);
    }
  }
  transcript.scrollTop = transcript.scrollHeight;
}

for (const button of modes) {
  button.addEventListener('click', () => {
    mode = button.dataset.mode;
    for (const tab of modes) tab.setAttribute('aria-pressed', String(tab === button));
    prompt.placeholder = mode === 'plan' ? 'What would you like to study?' : 'Ask about classes, AI terms, or study time';
    status.textContent = '';
    render();
  });
}

document.querySelector('#reset').addEventListener('click', () => {
  chats[mode] = [];
  prompt.value = '';
  status.textContent = '';
  render();
  prompt.focus();
});

form.addEventListener('submit', async (event) => {
  event.preventDefault();
  const question = prompt.value.trim();
  if (!question || busy) return;
  busy = true;
  for (const button of controls) button.disabled = true;
  const turns = chats[mode];
  const history = turns.slice(-10).flatMap((turn) => [
    { role: 'user', content: turn.prompt },
    { role: 'assistant', content: (turn.reply || JSON.stringify(turn.plan)).slice(0, 4000) },
  ]);
  turns.push({ prompt: question });
  prompt.value = '';
  status.textContent = mode === 'plan' ? 'Preparing your study plan…' : 'Thinking…';
  render();
  try {
    const response = await fetch('/api/chat/stream', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ mode, prompt: question, history }),
    });
    if (!response.ok || !response.body) throw new Error('The assistant could not start this reply. Please try again.');
    const turn = turns.at(-1);
    const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
    let pending = '';
    let completed = false;
    try {
      while (!completed) {
        const { value, done } = await reader.read();
        if (done) break;
        pending += value;
        const lines = pending.split('\n');
        pending = lines.pop();
        for (const line of lines) {
          if (!line) continue;
          const update = JSON.parse(line);
          if (update.error) throw new Error(update.error);
          if (update.delta) turn.reply = (turn.reply || '') + update.delta;
          if (typeof update.reply === 'string') turn.reply = update.reply;
          if (update.plan) turn.plan = update.plan;
          if (update.done) completed = true;
        }
        if (turn.reply || turn.plan) status.textContent = '';
        render();
      }
    } finally {
      await reader.cancel().catch(() => {});
    }
    if (!completed) throw new Error('The connection ended early. Please try again.');
    status.textContent = '';
  } catch (error) {
    turns.pop();
    if (!prompt.value) prompt.value = question;
    status.textContent = error.message || 'The request failed. Please try again.';
  } finally {
    busy = false;
    for (const button of controls) button.disabled = false;
    render();
    prompt.focus();
  }
});

render();
