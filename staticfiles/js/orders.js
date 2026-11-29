(function () {
  const box = document.getElementById('orders-box');
  if (!box) return;
  const csrf = document.querySelector('meta[name=csrf-token]').content;
  let lastNew = null;

  function beep() {
    try {
      const ctx = new (window.AudioContext || window.webkitAudioContext)();
      const o = ctx.createOscillator();
      o.frequency.value = 880;
      o.connect(ctx.destination);
      o.start();
      setTimeout(() => { o.stop(); ctx.close(); }, 350);
    } catch (e) {}
  }

  async function refresh() {
    try {
      const r = await fetch(box.dataset.url + location.search, {headers: {'X-Requested-With': 'fetch'}});
      if (!r.ok) return;
      box.innerHTML = await r.text();
      const el = box.querySelector('[data-new-count]');
      const n = el ? parseInt(el.dataset.newCount, 10) : 0;
      if (lastNew !== null && n > lastNew) beep();   // a new order arrived
      lastNew = n;
      document.title = (n ? '(' + n + ') ' : '') + 'Orders';
      document.getElementById('last-refresh').textContent = new Date().toLocaleTimeString();
    } catch (e) {}
  }

  // one handler for every status button inside the board
  box.addEventListener('click', async (e) => {
    const b = e.target.closest('[data-status-url]');
    if (!b) return;
    if (b.dataset.status === 'cancelled' && !confirm('Cancel this order?')) return;
    b.disabled = true;
    const r = await fetch(b.dataset.statusUrl, {
      method: 'POST',
      headers: {'X-CSRFToken': csrf, 'Content-Type': 'application/x-www-form-urlencoded'},
      body: 'status=' + encodeURIComponent(b.dataset.status),
    });
    if (!r.ok) {
      const d = await r.json().catch(() => ({}));
      alert(d.error || 'Could not update the order');
    }
    refresh();
  });

  document.getElementById('refresh-btn').addEventListener('click', refresh);
  refresh();
  setInterval(refresh, 8000);
})();