/* ==========================================================================
   app.js
   Page routing (single-page tab switching), theme toggle, and global
   refresh logic shared across pages.
   ========================================================================== */

const PAGES = ["dashboard", "expenses", "budgets", "recurring", "analytics", "predictions"];

function navigateTo(pageId) {
  PAGES.forEach((p) => {
    document.getElementById(`page-${p}`).classList.toggle("active", p === pageId);
    document.querySelectorAll(`.nav-link[data-page="${p}"]`).forEach((el) => el.classList.toggle("active", p === pageId));
  });
  closeSidebarMobile();
  window.location.hash = pageId;

  if (pageId === "dashboard") loadDashboard();
  if (pageId === "expenses") loadExpenses();
  if (pageId === "budgets") loadBudgets();
  if (pageId === "recurring") loadRecurring();
  if (pageId === "analytics") loadAnalytics();
  if (pageId === "predictions") loadPredictionsPage();
}

function refreshGlobalWidgets() {
  // Called after any mutation so the dashboard stays in sync even if the
  // user navigates back to it without a full reload.
  loadDashboard().catch(() => {});
}

function initTheme() {
  const saved = localStorage.getItem("expenseai-theme");
  // NOTE: localStorage is fine here since this is a static site context,
  // not a Claude.ai artifact (see project README for deployment notes).
  const theme = saved || (window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
  document.documentElement.setAttribute("data-theme", theme);
  document.getElementById("themeSwitch").checked = theme === "dark";
}

function toggleTheme(event) {
  const theme = event.target.checked ? "dark" : "light";
  document.documentElement.setAttribute("data-theme", theme);
  localStorage.setItem("expenseai-theme", theme);
  // Re-render charts so colors pick up new theme tokens
  if (document.getElementById("page-analytics").classList.contains("active")) loadAnalytics();
  if (document.getElementById("page-predictions").classList.contains("active")) loadPredictionsPage();
}

function openSidebarMobile() {
  document.getElementById("sidebar").classList.add("open");
  document.getElementById("sidebarOverlay").classList.add("show");
}
function closeSidebarMobile() {
  document.getElementById("sidebar").classList.remove("open");
  document.getElementById("sidebarOverlay").classList.remove("show");
}

document.addEventListener("DOMContentLoaded", () => {
  initTheme();
  populateCategorySelects();
  populateMonthSelect();

  document.querySelectorAll(".nav-link[data-page]").forEach((link) => {
    link.addEventListener("click", () => navigateTo(link.dataset.page));
  });
  document.getElementById("themeSwitch").addEventListener("change", toggleTheme);
  document.getElementById("mobileMenuBtn").addEventListener("click", openSidebarMobile);
  document.getElementById("sidebarOverlay").addEventListener("click", closeSidebarMobile);

  document.getElementById("expenseForm").addEventListener("submit", submitExpenseForm);
  document.getElementById("budgetForm").addEventListener("submit", submitBudgetForm);
  document.getElementById("recurringForm").addEventListener("submit", submitRecurringForm);
  document.getElementById("expenseFilterForm").addEventListener("submit", (e) => {
    e.preventDefault();
    applyExpenseFilters();
  });

  document.getElementById("addExpenseBtn").addEventListener("click", () => openExpenseModal());
  document.getElementById("addBudgetBtn").addEventListener("click", () => openBudgetModal());
  document.getElementById("addRecurringBtn").addEventListener("click", () => openRecurringModal());
  document.getElementById("resetFiltersBtn").addEventListener("click", resetExpenseFilters);
  document.getElementById("trainModelBtn").addEventListener("click", trainModel);
  document.getElementById("refreshPredictionBtn").addEventListener("click", refreshPrediction);

  document.getElementById("exportCsvBtn").addEventListener("click", () => {
    window.open(API.export.csvUrl(), "_blank");
  });
  document.getElementById("exportJsonBtn").addEventListener("click", () => {
    window.open(API.export.jsonUrl(), "_blank");
  });

  const initialPage = window.location.hash ? window.location.hash.replace("#", "") : "dashboard";
  navigateTo(PAGES.includes(initialPage) ? initialPage : "dashboard");
});
