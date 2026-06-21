/* ==========================================================================
   recurring.js
   Recurring expense templates: create, pause/resume, delete.
   ========================================================================== */

let editingRecurringId = null;

async function loadRecurring() {
  const tbody = document.getElementById("recurringTableBody");
  tbody.innerHTML = `<tr><td colspan="6" class="text-center py-4 text-muted">Loading…</td></tr>`;
  try {
    const items = await API.recurring.list();
    renderRecurringTable(items);
  } catch (err) {
    tbody.innerHTML = `<tr><td colspan="6" class="text-center py-4 text-danger">${err.message}</td></tr>`;
  }
}

function renderRecurringTable(items) {
  const tbody = document.getElementById("recurringTableBody");
  if (!items.length) {
    tbody.innerHTML = `<tr><td colspan="6"><div class="empty-state"><div class="glyph">🔁</div>No recurring expenses yet.</div></td></tr>`;
    return;
  }
  tbody.innerHTML = items
    .map(
      (r) => `
      <tr>
        <td style="font-weight:600;">${escapeHtml(r.title)}</td>
        <td><span class="category-chip">${escapeHtml(r.category)}</span></td>
        <td style="text-transform:capitalize;">${escapeHtml(r.frequency)}</td>
        <td>${formatDate(r.next_due_date)}</td>
        <td class="currency" style="font-weight:600;">${formatCurrency(r.amount)}</td>
        <td>
          <span class="badge-status ${r.active ? "green" : "orange"}">${r.active ? "Active" : "Paused"}</span>
        </td>
        <td class="row-actions text-end">
          <button title="${r.active ? "Pause" : "Resume"}" onclick="toggleRecurring(${r.id}, ${r.active})">${r.active ? "⏸️" : "▶️"}</button>
          <button title="Edit" onclick="openRecurringModal(${r.id})">✏️</button>
          <button title="Delete" onclick="deleteRecurring(${r.id})">🗑️</button>
        </td>
      </tr>`
    )
    .join("");
}

function openRecurringModal(id = null) {
  editingRecurringId = id;
  const modalEl = document.getElementById("recurringModal");
  const modal = bootstrap.Modal.getOrCreateInstance(modalEl);
  const form = document.getElementById("recurringForm");
  form.reset();
  document.getElementById("recurringModalTitle").textContent = id ? "Edit Recurring Expense" : "New Recurring Expense";

  if (id) {
    API.recurring.list().then((items) => {
      const r = items.find((x) => x.id === id);
      if (!r) return;
      form.elements["title"].value = r.title;
      form.elements["amount"].value = r.amount;
      form.elements["category"].value = r.category;
      form.elements["frequency"].value = r.frequency;
      form.elements["next_due_date"].value = r.next_due_date;
      form.elements["auto_generate"].checked = r.auto_generate;
    });
  } else {
    form.elements["next_due_date"].value = new Date().toISOString().slice(0, 10);
    form.elements["auto_generate"].checked = true;
  }
  modal.show();
}

async function submitRecurringForm(event) {
  event.preventDefault();
  const form = event.target;
  const data = Object.fromEntries(new FormData(form).entries());
  data.amount = parseFloat(data.amount);
  data.auto_generate = form.elements["auto_generate"].checked;

  try {
    if (editingRecurringId) {
      await API.recurring.update(editingRecurringId, data);
      showToast("Recurring expense updated");
    } else {
      await API.recurring.create(data);
      showToast("Recurring expense created");
    }
    bootstrap.Modal.getOrCreateInstance(document.getElementById("recurringModal")).hide();
    loadRecurring();
    refreshGlobalWidgets();
  } catch (err) {
    showToast(err.message, true);
  }
}

async function toggleRecurring(id, isActive) {
  try {
    if (isActive) {
      await API.recurring.pause(id);
      showToast("Recurring expense paused");
    } else {
      await API.recurring.resume(id);
      showToast("Recurring expense resumed");
    }
    loadRecurring();
    refreshGlobalWidgets();
  } catch (err) {
    showToast(err.message, true);
  }
}

async function deleteRecurring(id) {
  if (!confirm("Delete this recurring expense?")) return;
  try {
    await API.recurring.remove(id);
    showToast("Recurring expense deleted");
    loadRecurring();
    refreshGlobalWidgets();
  } catch (err) {
    showToast(err.message, true);
  }
}
