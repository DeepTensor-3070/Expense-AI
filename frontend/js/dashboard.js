/* ==========================================================================
   dashboard.js
   Renders dashboard summary cards, the prediction banner, and the
   upcoming-recurring list.
   ========================================================================== */

async function loadDashboard() {
  const root = document.getElementById("dashboardCards");
  try {
    const summary = await API.dashboard.summary();
    renderDashboard(summary);
  } catch (err) {
    root.innerHTML = `<div class="led-card empty-state"><div class="glyph">⚠</div>Could not load dashboard: ${err.message}</div>`;
  }
}

function renderDashboard(summary) {
  const usage = summary.budget_usage_percentage ?? 0;
  const usageColor = budgetColor(usage);

  document.getElementById("dashboardCards").innerHTML = `
    <div class="col-12 col-md-6 col-xl-3">
      <div class="led-card stat-card">
        <div class="stat-icon">💳</div>
        <div class="stat-label">Total Expenses</div>
        <div class="stat-value currency">${formatCurrency(summary.total_expenses)}</div>
        <div class="stat-sub">${summary.total_transactions} transactions logged</div>
      </div>
    </div>
    <div class="col-12 col-md-6 col-xl-3">
      <div class="led-card stat-card">
        <div class="stat-icon">📅</div>
        <div class="stat-label">This Month</div>
        <div class="stat-value currency">${formatCurrency(summary.current_month_spending)}</div>
        <div class="stat-sub">${monthName(new Date().getMonth() + 1)} spending so far</div>
      </div>
    </div>
    <div class="col-12 col-md-6 col-xl-3">
      <div class="led-card stat-card ${usage >= 90 ? "accent-rose" : usage >= 50 ? "accent-amber" : ""}">
        <div class="stat-icon">🎯</div>
        <div class="stat-label">Remaining Budget</div>
        <div class="stat-value currency">${summary.remaining_budget != null ? formatCurrency(summary.remaining_budget) : "—"}</div>
        ${summary.monthly_budget != null ? `
          <div class="budget-meter"><div class="fill ${usageColor}" style="width:${Math.min(usage, 100)}%"></div></div>
          <div class="stat-sub">${usage}% of ${formatCurrency(summary.monthly_budget)} used</div>
        ` : `<div class="stat-sub">No budget set for this month</div>`}
      </div>
    </div>
    <div class="col-12 col-md-6 col-xl-3">
      <div class="led-card stat-card accent-amber">
        <div class="stat-icon">📈</div>
        <div class="stat-label">Highest Expense</div>
        <div class="stat-value currency">${summary.highest_expense ? formatCurrency(summary.highest_expense.amount) : "—"}</div>
        <div class="stat-sub">${summary.highest_expense ? summary.highest_expense.title : "No expenses yet"}</div>
      </div>
    </div>
  `;

  // Prediction banner
  const predicted = summary.predicted_next_month ?? 0;
  const confidence = Math.round((summary.prediction_confidence ?? 0) * 100);
  document.getElementById("predictionBanner").innerHTML = `
    <div class="prediction-banner">
      <div class="ghost-num">AI</div>
      <div class="label">Predicted Next Month Spending</div>
      <div class="value currency">${formatCurrency(predicted)}</div>
      <span class="confidence-pill">Confidence ${confidence}%</span>
    </div>
  `;

  // Upcoming recurring
  const recurringEl = document.getElementById("dashboardUpcoming");
  if (!summary.upcoming_recurring || summary.upcoming_recurring.length === 0) {
    recurringEl.innerHTML = `<div class="empty-state"><div class="glyph">🗓</div>No recurring expenses due in the next 7 days.</div>`;
  } else {
    recurringEl.innerHTML = summary.upcoming_recurring
      .map(
        (r) => `
        <div class="recurring-chip">
          <div>
            <div style="font-weight:600;">${escapeHtml(r.title)}</div>
            <div class="due">${escapeHtml(r.frequency)}</div>
          </div>
          <div style="text-align:right;">
            <div class="currency" style="font-weight:600;">${formatCurrency(r.amount)}</div>
            <div class="due">due ${formatDate(r.next_due_date)}</div>
          </div>
        </div>`
      )
      .join("");
  }
}

function budgetColor(usage) {
  if (usage < 50) return "green";
  if (usage < 75) return "yellow";
  if (usage < 90) return "orange";
  return "red";
}

function escapeHtml(str) {
  const div = document.createElement("div");
  div.textContent = str ?? "";
  return div.innerHTML;
}
