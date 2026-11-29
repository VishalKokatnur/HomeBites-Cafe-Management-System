(function () {
  const root = document.getElementById('menu-root');
  const key = 'cart:' + root.dataset.token;
  const items = {};
  document.querySelectorAll('[data-item]').forEach(el => {
    items[el.dataset.item] = {name: el.dataset.name, price: parseFloat(el.dataset.price)};
  });

  // load the saved cart, and drop items that are no longer on the menu
  let cart = {};
  try { cart = JSON.parse(localStorage.getItem(key) || '{}'); } catch (e) {}
  Object.keys(cart).forEach(id => { if (!items[id]) delete cart[id]; });

  const money = v => '₹' + (Math.round(v * 100) / 100).toString();
  const total = () => Object.entries(cart).reduce((s, [id, q]) => s + items[id].price * q, 0);
  const count = () => Object.values(cart).reduce((s, q) => s + q, 0);
  const save = () => { try { localStorage.setItem(key, JSON.stringify(cart)); } catch (e) {} };

  function render() {
    // 1) menu rows: show "Add" or the - qty + buttons
    document.querySelectorAll('[data-item]').forEach(el => {
      const q = cart[el.dataset.item] || 0;
      el.querySelector('.add').style.display = q ? 'none' : '';
      el.querySelector('.qty').style.display = q ? 'flex' : 'none';
      el.querySelector('.qty span').textContent = q;
    });
    // 2) bottom cart bar
    const n = count();
    document.getElementById('cartbar').classList.toggle('show', n > 0);
    document.getElementById('cart-count').textContent = n + (n === 1 ? ' item' : ' items');
    document.getElementById('cart-total').textContent = money(total());
    // 3) cart list inside the pop-up
    const list = document.getElementById('cart-list');
    list.innerHTML = '';
    Object.entries(cart).forEach(([id, q]) => {
      const d = document.createElement('div');
      d.className = 'd-flex justify-content-between align-items-center mb-2';
      d.innerHTML = '<div><div class="fw-semibold"></div><small class="text-muted"></small></div>' +
        '<div class="qty" data-id="' + id + '"><button data-act="dec">−</button><span>' + q + '</span><button data-act="inc">+</button></div>';
      d.querySelector('.fw-semibold').textContent = items[id].name;
      d.querySelector('small').textContent = money(items[id].price) + ' × ' + q + ' = ' + money(items[id].price * q);
      list.appendChild(d);
    });
    document.getElementById('modal-total').textContent = money(total());
    if (!n) { const m = bootstrap.Modal.getInstance(document.getElementById('cartModal')); if (m) m.hide(); }
    save();
  }

  function change(id, delta) {
    cart[id] = Math.min(20, (cart[id] || 0) + delta);
    if (cart[id] <= 0) delete cart[id];
    render();
  }

  // one click handler for every + / − / Add button
  document.addEventListener('click', e => {
    const b = e.target.closest('[data-act]');
    if (!b) return;
    const holder = b.closest('[data-item]') || b.closest('[data-id]');
    change(holder.dataset.item || holder.dataset.id, b.dataset.act === 'dec' ? -1 : 1);
  });

  // Place Order: send ids + quantities to the server
  document.getElementById('place-btn').addEventListener('click', async function () {
    const btn = this, err = document.getElementById('cart-error');
    err.classList.add('d-none');
    btn.disabled = true; btn.textContent = 'Placing order…';
    try {
      const r = await fetch(root.dataset.orderUrl, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': document.querySelector('meta[name=csrf-token]').content,
        },
        body: JSON.stringify({
          items: Object.entries(cart).map(([id, qty]) => ({id: +id, qty})),
          note: document.getElementById('cart-note').value,
        }),
      });
      const d = await r.json();
      if (d.ok) { try { localStorage.removeItem(key); } catch (e) {} location.href = d.url; return; }
      err.textContent = d.error || 'Something went wrong. Please try again.';
    } catch (e) { err.textContent = 'No connection. Please try again.'; }
    err.classList.remove('d-none');
    btn.disabled = false; btn.textContent = 'Place Order';
  });

  render();
})();