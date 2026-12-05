const API = '/api';
let categories = [];
let editingTxId = null;
let editingCatId = null;

// ========== Navigation ==========
document.querySelectorAll('.nav-item').forEach(btn => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('.nav-item').forEach(b => b.classList.remove('active'));
    document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
    btn.classList.add('active');
    document.getElementById(`page-${btn.dataset.page}`).classList.add('active');

    if (btn.dataset.page === 'overview') loadOverview();
    if (btn.dataset.page === 'transactions') loadTransactions();
    if (btn.dataset.page === 'categories') loadCategories();
    if (btn.dataset.page === 'settings') loadSettings();
  });
});

// ========== Helpers ==========
function formatMoney(n) {
  return new Intl.NumberFormat('ru-RU', { style: 'currency', currency: 'RUB', maximumFractionDigits: 0 }).format(n);
}

function today() {
  return new Date().toISOString().slice(0, 10);
}

function monthStart() {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-01`;
}

async function api(path, options = {}) {
  const res = await fetch(API + path, {
    headers: { 'Content-Type': 'application/json', ...options.headers },
    ...options
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || 'Ошибка запроса');
  }
  if (res.status === 204) return null;
  return res.json();
}

// ========== Overview ==========
async function loadOverview() {
  const from = document.getElementById('overview-from').value || monthStart();
  const to = document.getElementById('overview-to').value || today();
  document.getElementById('overview-from').value = from;
  document.getElementById('overview-to').value = to;

  try {
    const data = await api(`/reports/summary?from=${from}&to=${to}`);
    document.getElementById('total-income').textContent = formatMoney(data.total_income);
    document.getElementById('total-expense').textContent = formatMoney(data.total_expense);
    document.getElementById('balance').textContent = formatMoney(data.balance);
    document.getElementById('tax-amount').textContent = data.tax.enabled
      ? formatMoney(data.tax.amount)
      : 'выкл';

    const max = Math.max(...data.by_category.map(c => c.amount), 1);
    const container = document.getElementById('by-category');
    if (data.by_category.length === 0) {
      container.innerHTML = '<p style="color:var(--text-muted)">Нет данных за период</p>';
    } else {
      container.innerHTML = data.by_category.map(c => `
        <div class="cat-bar-row">
          <div class="cat-bar-name">${c.name}</div>
          <div class="cat-bar-track">
            <div class="cat-bar-fill" style="width:${(c.amount / max) * 100}%;background:var(--primary)"></div>
          </div>
          <div class="cat-bar-amount">${formatMoney(c.amount)}</div>
        </div>
      `).join('');
    }
  } catch (e) {
    console.error(e);
  }
}

// ========== Transactions ==========
async function loadTransactions() {
  const type = document.getElementById('tx-filter-type').value;
  let url = '/transactions?limit=100';
  if (type) url += `&type=${type}`;

  try {
    const list = await api(url);
    const tbody = document.getElementById('tx-table-body');
    if (list.length === 0) {
      tbody.innerHTML = '<tr><td colspan="6" style="text-align:center;color:var(--text-muted)">Нет транзакций</td></tr>';
      return;
    }
    tbody.innerHTML = list.map(tx => {
      const catName = categories.find(c => c.id === tx.category_id)?.name || '—';
      return `
        <tr>
          <td>${tx.date}</td>
          <td><span class="badge badge-${tx.type}">${tx.type === 'income' ? 'Доход' : 'Расход'}</span></td>
          <td>${catName}</td>
          <td class="amount-${tx.type}">${tx.type === 'income' ? '+' : '−'}${formatMoney(tx.amount)}</td>
          <td>${tx.comment || '—'}</td>
          <td class="actions">
            <button class="btn-icon" onclick="editTransaction(${tx.id})" title="Редактировать">✏️</button>
            <button class="btn-icon" onclick="deleteTransaction(${tx.id})" title="Удалить">🗑</button>
          </td>
        </tr>
      `;
    }).join('');
  } catch (e) {
    alert(e.message);
  }
}

async function openTxModal(tx = null) {
  editingTxId = tx ? tx.id : null;
  document.getElementById('tx-modal-title').textContent = tx ? 'Редактировать транзакцию' : 'Новая транзакция';
  document.getElementById('tx-id').value = tx ? tx.id : '';
  document.getElementById('tx-type').value = tx ? tx.type : 'expense';
  document.getElementById('tx-amount').value = tx ? tx.amount : '';
  document.getElementById('tx-date').value = tx ? tx.date : today();
  document.getElementById('tx-comment').value = tx ? (tx.comment || '') : '';
  await filterCategoriesByType();
  if (tx) document.getElementById('tx-category').value = tx.category_id;
  document.getElementById('tx-modal').classList.add('open');
}

function closeTxModal() {
  document.getElementById('tx-modal').classList.remove('open');
  editingTxId = null;
}

async function filterCategoriesByType() {
  const type = document.getElementById('tx-type').value;
  const select = document.getElementById('tx-category');
  const filtered = categories.filter(c => c.type === type);
  select.innerHTML = filtered.map(c => `<option value="${c.id}">${c.name}</option>`).join('');
}

async function saveTransaction(e) {
  e.preventDefault();
  const data = {
    type: document.getElementById('tx-type').value,
    amount: parseFloat(document.getElementById('tx-amount').value),
    category_id: parseInt(document.getElementById('tx-category').value),
    date: document.getElementById('tx-date').value,
    comment: document.getElementById('tx-comment').value
  };
  try {
    if (editingTxId) {
      await api(`/transactions/${editingTxId}`, { method: 'PUT', body: JSON.stringify(data) });
    } else {
      await api('/transactions', { method: 'POST', body: JSON.stringify(data) });
    }
    closeTxModal();
    loadTransactions();
  } catch (err) {
    alert(err.message);
  }
}

async function editTransaction(id) {
  try {
    const tx = await api(`/transactions/${id}`);
    openTxModal(tx);
  } catch (e) {
    alert(e.message);
  }
}

async function deleteTransaction(id) {
  if (!confirm('Удалить транзакцию?')) return;
  try {
    await api(`/transactions/${id}`, { method: 'DELETE' });
    loadTransactions();
  } catch (e) {
    alert(e.message);
  }
}

// ========== Categories ==========
async function loadCategories() {
  try {
    categories = await api('/categories');
    const grid = document.getElementById('categories-grid');
    grid.innerHTML = categories.map(c => `
      <div class="cat-card">
        <div class="cat-color" style="background:${c.color}"></div>
        <div class="cat-info">
          <div class="cat-name">${c.name}</div>
          <div class="cat-type">${c.type === 'income' ? 'Доход' : 'Расход'}</div>
        </div>
        <div class="cat-actions">
          <button class="btn-icon" onclick="editCategory(${c.id})">✏️</button>
          <button class="btn-icon" onclick="deleteCategory(${c.id})">🗑</button>
        </div>
      </div>
    `).join('');
  } catch (e) {
    console.error(e);
  }
}

function openCatModal(cat = null) {
  editingCatId = cat ? cat.id : null;
  document.getElementById('cat-modal-title').textContent = cat ? 'Редактировать категорию' : 'Новая категория';
  document.getElementById('cat-id').value = cat ? cat.id : '';
  document.getElementById('cat-name').value = cat ? cat.name : '';
  document.getElementById('cat-type').value = cat ? cat.type : 'expense';
  document.getElementById('cat-color').value = cat ? cat.color : '#6366f1';
  document.getElementById('cat-modal').classList.add('open');
}

function closeCatModal() {
  document.getElementById('cat-modal').classList.remove('open');
  editingCatId = null;
}

async function saveCategory(e) {
  e.preventDefault();
  const data = {
    name: document.getElementById('cat-name').value,
    type: document.getElementById('cat-type').value,
    color: document.getElementById('cat-color').value
  };
  try {
    if (editingCatId) {
      await api(`/categories/${editingCatId}`, { method: 'PUT', body: JSON.stringify(data) });
    } else {
      await api('/categories', { method: 'POST', body: JSON.stringify(data) });
    }
    closeCatModal();
    loadCategories();
  } catch (err) {
    alert(err.message);
  }
}

async function editCategory(id) {
  const cat = categories.find(c => c.id === id);
  if (cat) openCatModal(cat);
}

async function deleteCategory(id) {
  if (!confirm('Удалить категорию?')) return;
  try {
    await api(`/categories/${id}`, { method: 'DELETE' });
    loadCategories();
  } catch (e) {
    alert(e.message);
  }
}

// ========== Settings ==========
async function loadSettings() {
  try {
    const s = await api('/settings');
    document.getElementById('tax-enabled').checked = s.tax_enabled;
    document.getElementById('tax-rate').value = s.tax_rate;
  } catch (e) {
    console.error(e);
  }
}

async function saveSettings() {
  const data = {
    tax_enabled: document.getElementById('tax-enabled').checked,
    tax_rate: parseFloat(document.getElementById('tax-rate').value)
  };
  try {
    await api('/settings', { method: 'PUT', body: JSON.stringify(data) });
  } catch (e) {
    alert(e.message);
  }
}

// ========== Init ==========
async function init() {
  try {
    await api('/health');
    document.getElementById('api-status').textContent = '● API online';
    document.getElementById('api-status').style.color = 'var(--income)';
  } catch {
    document.getElementById('api-status').textContent = '● API offline';
    document.getElementById('api-status').style.color = 'var(--expense)';
  }

  await loadCategories();
  document.getElementById('overview-from').value = monthStart();
  document.getElementById('overview-to').value = today();
  loadOverview();
}

init();