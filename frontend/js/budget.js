/* ==========================================================================
   budget.js
   Monthly budget creation, history table, and visual usage indicators.
   ========================================================================== */

let editingBudgetId = null;

async function loadBudgets() {
  const container = document.getElementById("budgetTableBody");
  container.innerHTML = `<tr><td colspan="6" class="text-center py-4 text-muted">Loading…</td></tr>`;
  try {
    const budgets = await API.budgets.list();
    renderBudgetTable(budgets);
  } catch (err) {
    container.innerHTML = `<tr><td colspan="6" class="text-center py-4 text-danger">${err.message}</td></tr>`;
  }
}

function renderBudgetTable(budgets) {
  const tbody = document.getElementById("budgetTableBody");
  if (!budgets.length) {
    tbody.innerHTML = `<tr><td colspan="6"><div class="empty-state"><div class="glyph">🎯</div>No budgets set yet. Create one to start tracking.</div></td></tr>`;
    return;
  }
  tbody.innerHTML = budgets
    .map(
      (b) => `
      <tr>
        <td style="font-weight:600;">${monthName(b.month)} ${b.year}</td>
        <td class="currency">${formatCurrency(b.budget_amount)}</td>
        <td class="currency">${formatCurrency(b.spent_amount)}</td>
        <td class="currency">${formatCurrency(b.remaining_amount)}</td>
        <td style="min-width:160px;">
          <div class="budget-meter"><div class="fill ${b.status_color}" style="width:${Math.min(b.usage_percentage, 100)}%"></div></div>
          <span class="badge-status ${b.status_color}">${b.usage_percentage}% used</span>
        </td>
        <td class="row-actions text-end">
          <button title="Edit" onclick="openBudgetModal(${b.id})">✏️</button>
          <button title="Delete" onclick="deleteBudget(${b.id})">🗑️</button>
        </td>
      </tr>`
    )
    .join("");
}

function openBudgetModal(id = null) {
  editingBudgetId = id;
  const modalEl = document.getElementById("budgetModal");
  const modal = bootstrap.Modal.getOrCreateInstance(modalEl);
  const form = document.getElementById("budgetForm");
  form.reset();
  document.getElementById("budgetModalTitle").textContent = id ? "Edit Budget" : "Set Monthly Budget";

  const monthSelect = form.elements["month"];
  const yearInput = form.elements["year"];
  monthSelect.disabled = !!id;
  yearInput.readOnly = !!id;

  if (id) {
    API.budgets.get(id).then((budget) => {
      monthSelect.value = budget.month;
      yearInput.value = budget.year;
      form.elements["budget_amount"].value = budget.budget_amount;
      form.elements["warning_threshold"].value = budget.warning_threshold;
    });
  } else {
    const now = new Date();
    monthSelect.value = now.getMonth() + 1;
    yearInput.value = now.getFullYear();
    form.elements["warning_threshold"].value = 75;
  }
  modal.show();
}

async function submitBudgetForm(event) {
  event.preventDefault();
  const form = event.target;
  const data = Object.fromEntries(new FormData(form).entries());
  data.month = parseInt(data.month, 10);
  data.year = parseInt(data.year, 10);
  data.budget_amount = parseFloat(data.budget_amount);
  data.warning_threshold = parseFloat(data.warning_threshold || 75);

  try {
    if (editingBudgetId) {
      await API.budgets.update(editingBudgetId, {
        budget_amount: data.budget_amount,
        warning_threshold: data.warning_threshold,
      });
      showToast("Budget updated");
    } else {
      await API.budgets.create(data);
      showToast("Budget created");
    }
    bootstrap.Modal.getOrCreateInstance(document.getElementById("budgetModal")).hide();
    loadBudgets();
    refreshGlobalWidgets();
  } catch (err) {
    showToast(err.message, true);
  }
}

async function deleteBudget(id) {
  if (!confirm("Delete this budget?")) return;
  try {
    await API.budgets.remove(id);
    showToast("Budget deleted");
    loadBudgets();
    refreshGlobalWidgets();
  } catch (err) {
    showToast(err.message, true);
  }
}

function populateMonthSelect() {
  const selects = document.querySelectorAll(".month-select-target");
  selects.forEach((sel) => {
    sel.innerHTML = Array.from({ length: 12 }, (_, i) => i + 1)
      .map((m) => `<option value="${m}">${monthName(m)}</option>`)
      .join("");
  });
}
