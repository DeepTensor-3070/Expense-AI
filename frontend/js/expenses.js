/* ==========================================================================
   expenses.js
   Expense list, filters, sorting, search, and the add/edit modal.
   ========================================================================== */

const EXPENSE_CATEGORIES = [
  "Food", "Housing", "Transport", "Utilities", "Entertainment",
  "Health", "Shopping", "Education", "Travel", "Other",
];

let currentExpenseFilters = {};
let editingExpenseId = null;

async function loadExpenses() {
  const tbody = document.getElementById("expensesTableBody");
  tbody.innerHTML = `<tr><td colspan="6" class="text-center py-4 text-muted">Loading…</td></tr>`;
  try {
    const expenses = await API.expenses.list(currentExpenseFilters);
    renderExpenseTable(expenses);
  } catch (err) {
    tbody.innerHTML = `<tr><td colspan="6" class="text-center py-4 text-danger">${err.message}</td></tr>`;
  }
}

function renderExpenseTable(expenses) {
  const tbody = document.getElementById("expensesTableBody");
  if (!expenses.length) {
    tbody.innerHTML = `<tr><td colspan="6"><div class="empty-state"><div class="glyph">🧾</div>No expenses match these filters.</div></td></tr>`;
    return;
  }
  tbody.innerHTML = expenses
    .map(
      (e) => `
      <tr>
        <td>
          <div style="font-weight:600;">${escapeHtml(e.title)}</div>
          ${e.notes ? `<div style="font-size:0.76rem;color:var(--ink-soft);">${escapeHtml(e.notes)}</div>` : ""}
        </td>
        <td><span class="category-chip">${escapeHtml(e.category)}</span></td>
        <td>${formatDate(e.date)}</td>
        <td>${escapeHtml(e.payment_method)}</td>
        <td class="currency" style="font-weight:600;">${formatCurrency(e.amount)}</td>
        <td class="row-actions text-end">
          <button title="Edit" onclick="openExpenseModal(${e.id})">✏️</button>
          <button title="Delete" onclick="deleteExpense(${e.id})">🗑️</button>
        </td>
      </tr>`
    )
    .join("");
}

function populateCategorySelects() {
  const targets = document.querySelectorAll(".category-select-target");
  targets.forEach((sel) => {
    const includeAll = sel.dataset.includeAll === "true";
    sel.innerHTML =
      (includeAll ? `<option value="">All Categories</option>` : `<option value="" disabled selected>Select category</option>`) +
      EXPENSE_CATEGORIES.map((c) => `<option value="${c}">${c}</option>`).join("");
  });
}

function applyExpenseFilters() {
  const form = document.getElementById("expenseFilterForm");
  const data = new FormData(form);
  currentExpenseFilters = {
    category: data.get("category") || undefined,
    start_date: data.get("start_date") || undefined,
    end_date: data.get("end_date") || undefined,
    min_amount: data.get("min_amount") || undefined,
    max_amount: data.get("max_amount") || undefined,
    payment_method: data.get("payment_method") || undefined,
    search: data.get("search") || undefined,
    sort_by: data.get("sort_by") || "date",
    sort_order: data.get("sort_order") || "desc",
  };
  loadExpenses();
}

function resetExpenseFilters() {
  document.getElementById("expenseFilterForm").reset();
  currentExpenseFilters = {};
  loadExpenses();
}

async function openExpenseModal(id = null) {
  editingExpenseId = id;
  const modalEl = document.getElementById("expenseModal");
  const modal = bootstrap.Modal.getOrCreateInstance(modalEl);
  const form = document.getElementById("expenseForm");
  form.reset();
  document.getElementById("expenseModalTitle").textContent = id ? "Edit Expense" : "Add Expense";

  if (id) {
    try {
      const expense = await API.expenses.get(id);
      form.elements["title"].value = expense.title;
      form.elements["amount"].value = expense.amount;
      form.elements["category"].value = expense.category;
      form.elements["date"].value = expense.date;
      form.elements["payment_method"].value = expense.payment_method;
      form.elements["notes"].value = expense.notes || "";
    } catch (err) {
      showToast(err.message, true);
      return;
    }
  } else {
    form.elements["date"].value = new Date().toISOString().slice(0, 10);
  }
  modal.show();
}

async function submitExpenseForm(event) {
  event.preventDefault();
  const form = event.target;
  const data = Object.fromEntries(new FormData(form).entries());
  data.amount = parseFloat(data.amount);

  if (!data.amount || data.amount <= 0) {
    showToast("Amount must be greater than 0", true);
    return;
  }

  try {
    if (editingExpenseId) {
      await API.expenses.update(editingExpenseId, data);
      showToast("Expense updated");
    } else {
      await API.expenses.create(data);
      showToast("Expense added");
    }
    bootstrap.Modal.getOrCreateInstance(document.getElementById("expenseModal")).hide();
    loadExpenses();
    refreshGlobalWidgets();
  } catch (err) {
    showToast(err.message, true);
  }
}

async function deleteExpense(id) {
  if (!confirm("Delete this expense? This cannot be undone.")) return;
  try {
    await API.expenses.remove(id);
    showToast("Expense deleted");
    loadExpenses();
    refreshGlobalWidgets();
  } catch (err) {
    showToast(err.message, true);
  }
}
