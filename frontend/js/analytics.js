/* ==========================================================================
   analytics.js
   Category pie chart, monthly trend line chart, payment-method bar chart.
   Also drives the Predictions page (train/predict actions + chart).
   ========================================================================== */

let categoryChartInstance = null;
let monthlyChartInstance = null;
let paymentChartInstance = null;
let predictionChartInstance = null;

const CHART_PALETTE = [
  "#0E6B5C", "#C9851A", "#3D5A6C", "#B3402F", "#7FA0B5",
  "#1E7A4C", "#E0A53D", "#5B6660", "#2FB89B", "#94714A",
];

function chartTextColor() {
  return getComputedStyle(document.documentElement).getPropertyValue("--ink").trim();
}
function chartGridColor() {
  return getComputedStyle(document.documentElement).getPropertyValue("--line").trim();
}

async function loadAnalytics() {
  try {
    const [category, monthly, paymentMethod] = await Promise.all([
      API.analytics.category(),
      API.analytics.monthly(),
      API.analytics.paymentMethod(),
    ]);
    renderCategoryChart(category);
    renderMonthlyChart(monthly);
    renderPaymentChart(paymentMethod);
    renderCategoryTable(category);
  } catch (err) {
    showToast(err.message, true);
  }
}

function renderCategoryChart(data) {
  const ctx = document.getElementById("categoryPieChart");
  if (categoryChartInstance) categoryChartInstance.destroy();
  if (!data.length) return;
  categoryChartInstance = new Chart(ctx, {
    type: "pie",
    data: {
      labels: data.map((d) => d.category),
      datasets: [{ data: data.map((d) => d.total), backgroundColor: CHART_PALETTE }],
    },
    options: {
      plugins: { legend: { position: "bottom", labels: { color: chartTextColor(), boxWidth: 12, font: { size: 11 } } } },
      maintainAspectRatio: false,
    },
  });
}

function renderMonthlyChart(data) {
  const ctx = document.getElementById("monthlyLineChart");
  if (monthlyChartInstance) monthlyChartInstance.destroy();
  monthlyChartInstance = new Chart(ctx, {
    type: "line",
    data: {
      labels: data.map((d) => d.month),
      datasets: [
        {
          label: "Monthly Spending",
          data: data.map((d) => d.total),
          borderColor: "#0E6B5C",
          backgroundColor: "rgba(14,107,92,0.12)",
          fill: true,
          tension: 0.35,
          pointRadius: 3,
        },
      ],
    },
    options: {
      plugins: { legend: { display: false } },
      scales: {
        x: { ticks: { color: chartTextColor() }, grid: { color: chartGridColor() } },
        y: { ticks: { color: chartTextColor() }, grid: { color: chartGridColor() } },
      },
      maintainAspectRatio: false,
    },
  });
}

function renderPaymentChart(data) {
  const ctx = document.getElementById("paymentBarChart");
  if (paymentChartInstance) paymentChartInstance.destroy();
  paymentChartInstance = new Chart(ctx, {
    type: "bar",
    data: {
      labels: data.map((d) => d.payment_method),
      datasets: [{ label: "Total", data: data.map((d) => d.total), backgroundColor: "#3D5A6C", borderRadius: 6 }],
    },
    options: {
      plugins: { legend: { display: false } },
      scales: {
        x: { ticks: { color: chartTextColor() }, grid: { display: false } },
        y: { ticks: { color: chartTextColor() }, grid: { color: chartGridColor() } },
      },
      maintainAspectRatio: false,
    },
  });
}

function renderCategoryTable(data) {
  const tbody = document.getElementById("categoryAnalyticsBody");
  if (!tbody) return;
  if (!data.length) {
    tbody.innerHTML = `<tr><td colspan="4" class="text-center py-3 text-muted">No data yet.</td></tr>`;
    return;
  }
  tbody.innerHTML = data
    .map(
      (d) => `
      <tr>
        <td><span class="category-chip">${escapeHtml(d.category)}</span></td>
        <td class="currency">${formatCurrency(d.total)}</td>
        <td>${d.percentage}%</td>
        <td>${d.transaction_count}</td>
      </tr>`
    )
    .join("");
}

// ---------------------------------------------------------------------------
// Predictions page
// ---------------------------------------------------------------------------
async function loadPredictionsPage() {
  try {
    const monthly = await API.analytics.monthly();
    renderPredictionChart(monthly);
  } catch (err) {
    /* non-fatal */
  }
  await refreshPrediction();
}

function renderPredictionChart(monthly) {
  const ctx = document.getElementById("predictionChart");
  if (!ctx) return;
  if (predictionChartInstance) predictionChartInstance.destroy();
  predictionChartInstance = new Chart(ctx, {
    type: "bar",
    data: {
      labels: monthly.map((d) => d.month),
      datasets: [{ label: "Actual Monthly Spending", data: monthly.map((d) => d.total), backgroundColor: "#0E6B5C", borderRadius: 6 }],
    },
    options: {
      plugins: { legend: { display: false } },
      scales: {
        x: { ticks: { color: chartTextColor() }, grid: { display: false } },
        y: { ticks: { color: chartTextColor() }, grid: { color: chartGridColor() } },
      },
      maintainAspectRatio: false,
    },
  });
}

async function refreshPrediction() {
  const panel = document.getElementById("predictionPanel");
  panel.innerHTML = `<div class="text-muted">Loading prediction…</div>`;
  try {
    const result = await API.ml.predict();
    const confidence = Math.round(result.confidence_score * 100);
    panel.innerHTML = `
      <div class="prediction-banner mb-3">
        <div class="ghost-num">AI</div>
        <div class="label">Predicted Next Month Spending</div>
        <div class="value currency">${formatCurrency(result.predicted_next_month)}</div>
        <span class="confidence-pill">Confidence ${confidence}%</span>
      </div>
      ${result.projected_budget_status ? `
        <div class="led-card">
          <div class="section-title"><span class="tick"></span>Projected Budget Status</div>
          <p class="mb-1">${escapeHtml(result.projected_budget_status)}</p>
          <p class="text-muted" style="font-size:0.82rem;">Budget for next month: ${result.budget_amount != null ? formatCurrency(result.budget_amount) : "not set"}</p>
        </div>
      ` : `
        <div class="led-card empty-state">
          <div class="glyph">🎯</div>
          Set next month's budget to see a projected budget status here.
        </div>
      `}
    `;
  } catch (err) {
    panel.innerHTML = `<div class="empty-state"><div class="glyph">⚠</div>${err.message}</div>`;
  }
}

async function trainModel() {
  const btn = document.getElementById("trainModelBtn");
  const modelType = document.getElementById("modelTypeSelect").value;
  btn.disabled = true;
  btn.textContent = "Training…";
  try {
    const result = await API.ml.train(modelType);
    showToast(`Model trained on ${result.training_samples} months of data`);
    await refreshPrediction();
    refreshGlobalWidgets();
  } catch (err) {
    showToast(err.message, true);
  } finally {
    btn.disabled = false;
    btn.textContent = "Train Model";
  }
}
