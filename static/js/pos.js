(function () {
  const items = JSON.parse(document.getElementById('pos-items').textContent);
  const root = document.getElementById('pos-root');
  const taxPct = parseFloat(root.dataset.tax) || 0;
  const csrf = document.querySelector('meta[name=csrf-token]').content;
  const cart = {};
  let cat = 'all', q = '';
  const money = v => '₹' + (Math.round(v * 100) / 100).toString();
  const byId = Object.fromEntries(items.map(i => [i.id, i]));

  // left side: item buttons (filtered by category + search)
  function drawItems() {
    const grid = document.getElementById('pos-grid');
    grid.innerHTML = '';
    items.filter(i => (cat === 'all' || String(i.cat) === cat) && i.name.toLowerCase().includes(q)).forEach(i => {
      const col = document.createElement('div'); col.className = 'col-6 col-md-4 col-xl-3';
      const b = document.createElement('button');
      b.className = 'btn btn-outline-dark w-100 pos-item';
      b.innerHTML = '<div></div><small class="text-muted"></small>';
      b.firstChild.textContent = i.name; b.lastChild.textContent = money(i.price);
      b.onclick = () => { cart[i.id] = Math.min(20, (cart[i.id] || 0) + 1); drawCart(); };
      col.appendChild(b); grid.appendChild(col);
    });
  }

  // right side: the bill being built
  function drawCart() {
    const list = document.getElementById('pos-cart'); list.innerHTML = '';
    let sub = 0;
    Object.entries(cart).forEach(([id, n]) => {
      const it = byId[id]; sub += it.price * n;
      const row = document.createElement('div');
      row.className = 'd-flex justify-content-between align-items-center border-bottom py-2';
      row.innerHTML = '<div><div class="fw-semibold"></div><small class="text-muted"></small></div>' +
        '<div class="qty"><button class="m">−</button><span>' + n + '</span><button class="p">+</button><button class="x bg-danger">×</button></div>';
      row.querySelector('.fw-semibold').textContent = it.name;
      row.querySelector('small').textContent = money(it.price) + ' × ' + n;
      row.querySelector('.m').onclick = () => { if (--cart[id] <= 0) delete cart[id]; drawCart(); };
      row.querySelector('.p').onclick = () => { cart[id] = Math.min(20, cart[id] + 1); drawCart(); };
      row.querySelector('.x').onclick = () => { delete cart[id]; drawCart(); };
      list.appendChild(row);
    });
    if (!Object.keys(cart).length) list.innerHTML = '<div class="text-muted py-4 text-center">Tap items to add</div>';
    const tax = Math.round(sub * taxPct) / 100;
    document.getElementById('pos-sub').textContent = money(sub);
    document.getElementById('pos-tax-row').style.display = taxPct ? '' : 'none';
    document.getElementById('pos-tax').textContent = money(tax);
    document.getElementById('pos-total').textContent = money(sub + tax);
  }

  document.querySelectorAll('[data-cat]').forEach(b => b.onclick = () => {
    cat = b.dataset.cat;
    document.querySelectorAll('[data-cat]').forEach(x => x.classList.toggle('active', x === b));
    drawItems();
  });
  document.getElementById('pos-search').oninput = e => { q = e.target.value.toLowerCase(); drawItems(); };
  document.getElementById('pos-clear').onclick = () => { Object.keys(cart).forEach(k => delete cart[k]); drawCart(); };
  
  // UPI: payment is confirmed on the next screen, after the customer scans the QR
  const paidBox = document.getElementById('pos-paid');
  const paidLabel = document.getElementById('pos-paid-label');
  function syncMethod() {
    const upi = document.querySelector('input[name=method]:checked').value === 'upi';
    paidBox.disabled = upi;
    paidBox.checked = !upi;
    paidLabel.textContent = upi
      ? 'UPI: the QR appears on the next screen. Mark paid there once the money arrives.'
      : 'Payment received';
  }
  document.querySelectorAll('input[name=method]').forEach(r => r.onchange = syncMethod);
  syncMethod();

  // Generate Bill: send ids + quantities, the server works out the real prices
  document.getElementById('pos-go').onclick = async function () {
    const err = document.getElementById('pos-error'); err.classList.add('d-none');
    if (!Object.keys(cart).length) { err.textContent = 'Add at least one item.'; err.classList.remove('d-none'); return; }
    this.disabled = true;
    const r = await fetch(root.dataset.url, {
      method: 'POST', headers: {'Content-Type': 'application/json', 'X-CSRFToken': csrf},
      body: JSON.stringify({
        items: Object.entries(cart).map(([id, qty]) => ({id: +id, qty})),
        table_id: document.getElementById('pos-table').value,
        method: document.querySelector('input[name=method]:checked').value,
        paid: document.getElementById('pos-paid').checked,
        reference: document.getElementById('pos-ref').value,
      })});
    const d = await r.json().catch(() => ({}));
    if (d.ok) { location.href = d.url; return; }
    err.textContent = d.error || 'Could not create the bill.'; err.classList.remove('d-none'); this.disabled = false;
  };
  drawItems(); drawCart();
})();