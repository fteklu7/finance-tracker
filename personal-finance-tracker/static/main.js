async function loadCharts() {
  const catRes = await fetch("/api/spending_by_category");
  const catData = await catRes.json();

  const monthRes = await fetch("/api/monthly_trend");
  const monthData = await monthRes.json();

  const categoryCtx = document.getElementById("categoryChart");
  const monthlyCtx = document.getElementById("monthlyChart");

  if (categoryCtx) {
    new Chart(categoryCtx, {
      type: "bar",
      data: {
        labels: catData.labels,
        datasets: [{ label: "Net Total", data: catData.values }]
      },
      options: { responsive: true }
    });
  }

  if (monthlyCtx) {
    new Chart(monthlyCtx, {
      type: "line",
      data: {
        labels: monthData.labels,
        datasets: [{ label: "Monthly Net", data: monthData.values }]
      },
      options: { responsive: true }
    });
  }
}

async function loadBudgetAlerts() {
  const input = document.getElementById("alertMonth");
  const month = input ? input.value : "";
  const res = await fetch(`/api/budget_alerts?month=${encodeURIComponent(month)}`);
  const data = await res.json();

  const container = document.getElementById("alerts");
  if (!container) return;

  container.innerHTML = "";
  if (!data.alerts || data.alerts.length === 0) {
    container.innerHTML = `<p class="muted">No alerts for ${data.month}.</p>`;
    return;
  }

  for (const a of data.alerts) {
    const div = document.createElement("div");
    div.className = "alert";
    div.innerHTML = `
      <div><strong>${a.message}</strong></div>
      <div class="muted">Budget: $${a.budget.toFixed(2)} • Spent: $${a.spent.toFixed(2)}</div>
    `;
    container.appendChild(div);
  }
}
