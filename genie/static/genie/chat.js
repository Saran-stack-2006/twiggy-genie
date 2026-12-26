const $ = (id) => document.getElementById(id);
const csrf = document.querySelector('[name=csrfmiddlewaretoken]').value;
let busy = false;

function add(text, cls) {
  const p = document.createElement('p');
  p.textContent = text;          // textContent, never innerHTML: model and restaurant text is untrusted
  p.className = cls;
  $('log').append(p);
  p.scrollIntoView({ block: 'end' });
  return p;
}

async function refreshCart() {
  const c = await (await fetch('/chat/cart/')).json();
  $('cart').textContent = c.items.length
    ? c.items.map(i => `${i.qty} × ${i.name}  ₹${i.qty * i.price}`).join('\n') + `\n\nTotal ₹${c.total}`
    : 'Empty';
}

function addPreview(text) {
  const box = document.createElement('div');
  box.className = 'preview';
  const pre = document.createElement('pre');
  pre.textContent = text;
  const actions = document.createElement('div');
  actions.className = 'actions';
  const yes = document.createElement('button'); yes.textContent = 'Yes, place order'; yes.type = 'button';
  const no = document.createElement('button'); no.textContent = 'No'; no.type = 'button'; no.className = 'ghost';
  yes.onclick = () => { box.querySelectorAll('button').forEach(b => b.disabled = true); send('yes'); };
  no.onclick = () => { box.querySelectorAll('button').forEach(b => b.disabled = true); send('no'); };
  actions.append(yes, no);
  box.append(pre, actions);
  $('log').append(box);
  box.scrollIntoView({ block: 'end' });
}

function handle(ev) {
  if (ev.type === 'text') add(ev.text, 'bot');
  else if (ev.type === 'tool') add('→ ' + ev.name + ' ' + JSON.stringify(ev.args), 'tool');
  else if (ev.type === 'tool_result') { add((ev.ok ? '✓ ' : '✗ ') + ev.summary, 'tool' + (ev.ok ? '' : ' bad')); refreshCart(); }
  else if (ev.type === 'preview') addPreview(ev.text);
  else if (ev.type === 'order') { $('orders').textContent = `Order #${ev.order_id}: ${ev.status}`; refreshCart(); }
  else if (ev.type === 'error') add(ev.text, 'bot');
}

async function send(text) {
  if (busy) return;
  busy = true;
  $('send').disabled = true;
  add(text, 'me');
  try {
    const res = await fetch('/chat/send/', {
      method: 'POST',
      headers: { 'X-CSRFToken': csrf, 'Content-Type': 'application/json' },
      body: JSON.stringify({ text })
    });
    if (!res.ok) throw new Error('HTTP ' + res.status);
    const reader = res.body.pipeThrough(new TextDecoderStream()).getReader();
    let buf = '';
    for (;;) {
      const { value, done } = await reader.read();
      if (done) break;
      buf += value;
      const parts = buf.split('\n\n');
      buf = parts.pop();
      for (const part of parts) if (part.startsWith('data: ')) handle(JSON.parse(part.slice(6)));
    }
  } catch (e) {
    add('Connection problem. Please try again.', 'bot');
  } finally {
    busy = false;
    $('send').disabled = false;
    refreshCart();
    $('text').focus();
  }
}

$('form').onsubmit = (e) => { e.preventDefault(); const t = $('text').value.trim(); if (t) { $('text').value = ''; send(t); } };
$('reset').onclick = async () => {
  await fetch('/chat/reset/', { method: 'POST', headers: { 'X-CSRFToken': csrf } });
  $('log').innerHTML = '';
  add('New chat started. What would you like to eat?', 'bot');
};
refreshCart();