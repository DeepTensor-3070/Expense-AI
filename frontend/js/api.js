/* ==========================================================================
   api.js
   Thin wrapper around the ExpenseAI REST API. Every other JS file calls
   through the `API` object so the base URL only lives in one place.
   ========================================================================== */

const API_BASE = (() => {
  // Allow overriding via a global set in index.html for deployed environments.
  if (window.EXPENSE_AI_API_BASE) return window.EXPENSE_AI_API_BASE;
  return "http://localhost:8000";
})();

async function request(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = body.detail ? JSON.stringify(body.detail) : detail;
    } catch (_) {
      /* ignore parse errors */
    }
    throw new Error(detail || `Request failed: ${res.status}`);
  }
  if (res.status === 204) return null;
  const contentType = res.headers.get("content-type") || "";
  if (contentType.includes("application/json")) return res.json();
  return res.text();
}

function qs(params = {}) {
  const clean = Object.fromEntries(
    Object.entries(params).filter(([, v]) => v !== undefined && v !== null && v !== "")
  );
  const s = new URLSearchParams(clean).toString();
  return s ? `?${s}` : "";
}

const API = {
  base: API_BASE,

  // Dashboard
  dashboard: {
    summary: () => request("/dashboard/summary"),
  },

  // Expenses
  expenses: {
    list: (filters = {}) => request(`/expenses${qs(filters)}`),
    get: (id) => request(`/expenses/${id}`),
    create: (data) => request("/expenses", { method: "POST", body: JSON.stringify(data) }),
    update: (id, data) => request(`/expenses/${id}`, { method: "PUT", body: JSON.stringify(data) }),
    remove: (id) => request(`/expenses/${id}`, { method: "DELETE" }),
  },

  // Budgets
  budgets: {
    list: () => request("/budgets"),
    get: (id) => request(`/budgets/${id}`),
    getByMonthYear: async (month, year) => {
      const all = await request("/budgets");
      return all.find((b) => b.month === month && b.year === year) || null;
    },
    create: (data) => request("/budgets", { method: "POST", body: JSON.stringify(data) }),
    update: (id, data) => request(`/budgets/${id}`, { method: "PUT", body: JSON.stringify(data) }),
    remove: (id) => request(`/budgets/${id}`, { method: "DELETE" }),
  },

  // Recurring
  recurring: {
    list: (activeOnly = false) => request(`/recurring${qs({ active_only: activeOnly })}`),
    upcoming: (days = 7) => request(`/recurring/upcoming${qs({ days })}`),
    create: (data) => request("/recurring", { method: "POST", body: JSON.stringify(data) }),
    update: (id, data) => request(`/recurring/${id}`, { method: "PUT", body: JSON.stringify(data) }),
    pause: (id) => request(`/recurring/${id}/pause`, { method: "PUT" }),
    resume: (id) => request(`/recurring/${id}/resume`, { method: "PUT" }),
    remove: (id) => request(`/recurring/${id}`, { method: "DELETE" }),
  },

  // Analytics
  analytics: {
    category: () => request("/analytics/category"),
    monthly: () => request("/analytics/monthly"),
    paymentMethod: () => request("/analytics/payment-method"),
  },

  // ML
  ml: {
    train: (modelType = "linear_regression") =>
      request(`/ml/train${qs({ model_type: modelType })}`, { method: "POST" }),
    predict: () => request("/ml/predict"),
  },

  // Export
  export: {
    csvUrl: () => `${API_BASE}/export/csv`,
    jsonUrl: () => `${API_BASE}/export/json`,
  },
};

// ---------------------------------------------------------------------------
// Shared formatting helpers
// ---------------------------------------------------------------------------
function formatCurrency(value) {
  const n = Number(value || 0);
  return n.toLocaleString(undefined, {
    style: "currency",
    currency: "USD",
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });
}

function formatDate(value) {
  if (!value) return "—";
  const d = new Date(value + (value.length === 10 ? "T00:00:00" : ""));
  return d.toLocaleDateString(undefined, { year: "numeric", month: "short", day: "numeric" });
}

function showToast(message, isError = false) {
  let toast = document.getElementById("ledgerToast");
  if (!toast) {
    toast = document.createElement("div");
    toast.id = "ledgerToast";
    toast.className = "toast-ledger";
    document.body.appendChild(toast);
  }
  toast.textContent = message;
  toast.style.background = isError ? "var(--red-ok)" : "var(--ink)";
  toast.classList.add("show");
  clearTimeout(toast._hideTimer);
  toast._hideTimer = setTimeout(() => toast.classList.remove("show"), 3000);
}

function monthName(monthNum) {
  const names = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
  ];
  return names[(monthNum - 1 + 12) % 12];
}
