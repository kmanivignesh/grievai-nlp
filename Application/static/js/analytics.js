/* analytics.js — Chart.js charts for the analytics dashboard */

'use strict';

// ── Color Palette ──
const COLORS = {
  primary: '#0EA5E9',
  teal:    '#14B8A6',
  purple:  '#8B5CF6',
  orange:  '#F97316',
  red:     '#EF4444',
  green:   '#22C55E',
  indigo:  '#6366F1',
  pink:    '#EC4899',
};

const DEPT_COLORS = [
  '#0EA5E9','#14B8A6','#8B5CF6','#F97316',
  '#EF4444','#22C55E','#6366F1','#EC4899',
];

const DEPT_DISPLAY_MAP = {
  'RailMinIndia':   'Indian Railways',
  'MoHFW_INDIA':    'Ministry of Health',
  'RBI':            'Reserve Bank of India',
  'DelhiPolice':    'Delhi Police',
  'dtptraffic':     'Traffic Dept.',
  'TRAI_Ind':       'TRAI',
  'IncomeTaxIndia': 'Income Tax',
  'MoHUA_India':    'Min. Housing',
};

// ── Chart defaults ──
Chart.defaults.font.family = "'Inter', sans-serif";
Chart.defaults.plugins.legend.labels.padding = 16;

// ── Chart instances ──
let charts = {};

function destroyAll() {
  Object.values(charts).forEach(c => c && c.destroy());
  charts = {};
}

// ── Gradient helper ──
function makeGradient(ctx, color1, color2) {
  const g = ctx.createLinearGradient(0, 0, 0, 300);
  g.addColorStop(0,   color1 + 'CC');
  g.addColorStop(1,   color2 + '22');
  return g;
}

// ── Build charts ──
function buildCharts(data) {
  destroyAll();

  // ── 1. Department Bar Chart ──
  const deptLabels  = data.dept.map(r => DEPT_DISPLAY_MAP[r.department_label] || r.department_label);
  const deptCounts  = data.dept.map(r => r.cnt);
  const ctx1 = document.getElementById('deptChart')?.getContext('2d');
  if (ctx1) {
    charts.dept = new Chart(ctx1, {
      type: 'bar',
      data: {
        labels: deptLabels,
        datasets: [{
          label: 'Complaints',
          data: deptCounts,
          backgroundColor: DEPT_COLORS.map(c => c + 'CC'),
          borderColor: DEPT_COLORS,
          borderWidth: 2,
          borderRadius: 8,
          borderSkipped: false,
        }],
      },
      options: {
        responsive: true,
        maintainAspectRatio: true,
        animation: { duration: 1000, easing: 'easeOutQuart' },
        plugins: {
          legend: { display: false },
          tooltip: {
            callbacks: {
              label: ctx => ` ${ctx.parsed.y} complaint${ctx.parsed.y !== 1 ? 's' : ''}`,
            },
          },
        },
        scales: {
          x: { grid: { display: false }, ticks: { font: { size: 11 } } },
          y: {
            beginAtZero: true,
            grid: { color: 'rgba(0,0,0,0.05)' },
            ticks: { stepSize: 1, precision: 0 },
          },
        },
      },
    });
  }

  // ── 2. Priority Doughnut ──
  const PRIORITY_ORDER = ['High', 'Medium', 'Low'];
  const prioMap = Object.fromEntries(data.priority.map(r => [r.priority, r.cnt]));
  const prioLabels = PRIORITY_ORDER.filter(p => prioMap[p] !== undefined);
  const prioCounts = prioLabels.map(p => prioMap[p]);
  const prioColors = { High: COLORS.red, Medium: COLORS.orange, Low: COLORS.green };

  const ctx2 = document.getElementById('priorityChart')?.getContext('2d');
  if (ctx2) {
    charts.priority = new Chart(ctx2, {
      type: 'doughnut',
      data: {
        labels: prioLabels,
        datasets: [{
          data: prioCounts,
          backgroundColor: prioLabels.map(p => prioColors[p] + 'CC'),
          borderColor: prioLabels.map(p => prioColors[p]),
          borderWidth: 2,
          hoverOffset: 8,
        }],
      },
      options: {
        responsive: true,
        maintainAspectRatio: true,
        cutout: '65%',
        animation: { animateRotate: true, duration: 1000 },
        plugins: {
          legend: { position: 'bottom', labels: { usePointStyle: true, pointStyle: 'circle' } },
          tooltip: { callbacks: { label: ctx => ` ${ctx.label}: ${ctx.parsed}` } },
        },
      },
    });
  }

  // ── 3. Status Pie ──
  const STATUS_ORDER = ['Pending', 'In Progress', 'Solved'];
  const statusMap    = Object.fromEntries(data.status.map(r => [r.status, r.cnt]));
  const statusLabels = STATUS_ORDER.filter(s => statusMap[s] !== undefined);
  const statusCounts = statusLabels.map(s => statusMap[s]);
  const statusColors = { Pending: COLORS.orange, 'In Progress': COLORS.primary, Solved: COLORS.green };

  const ctx3 = document.getElementById('statusChart')?.getContext('2d');
  if (ctx3) {
    charts.status = new Chart(ctx3, {
      type: 'pie',
      data: {
        labels: statusLabels,
        datasets: [{
          data: statusCounts,
          backgroundColor: statusLabels.map(s => statusColors[s] + 'CC'),
          borderColor: statusLabels.map(s => statusColors[s]),
          borderWidth: 2,
          hoverOffset: 8,
        }],
      },
      options: {
        responsive: true,
        maintainAspectRatio: true,
        animation: { animateRotate: true, duration: 1000 },
        plugins: {
          legend: { position: 'bottom', labels: { usePointStyle: true, pointStyle: 'circle' } },
        },
      },
    });
  }

  // ── 4. Monthly Trend Line ──
  const monthlyData = [...data.monthly].reverse();
  const monthLabels = monthlyData.map(r => {
    const [y, m] = r.month.split('-');
    return new Date(y, m - 1).toLocaleString('en-IN', { month: 'short', year: '2-digit' });
  });
  const monthlyCounts = monthlyData.map(r => r.cnt);

  const ctx4 = document.getElementById('monthlyChart')?.getContext('2d');
  if (ctx4) {
    charts.monthly = new Chart(ctx4, {
      type: 'line',
      data: {
        labels: monthLabels,
        datasets: [{
          label: 'Complaints',
          data: monthlyCounts,
          borderColor: COLORS.purple,
          backgroundColor: makeGradient(ctx4, COLORS.purple, '#fff'),
          borderWidth: 2.5,
          pointBackgroundColor: COLORS.purple,
          pointRadius: 5,
          pointHoverRadius: 7,
          tension: 0.4,
          fill: true,
        }],
      },
      options: {
        responsive: true,
        maintainAspectRatio: true,
        animation: { duration: 1000 },
        plugins: {
          legend: { display: false },
        },
        scales: {
          x: { grid: { display: false } },
          y: {
            beginAtZero: true,
            grid: { color: 'rgba(0,0,0,0.05)' },
            ticks: { stepSize: 1, precision: 0 },
          },
        },
      },
    });
  }

  // ── 5. High Priority by Dept ──
  const highLabels = data.high_dept.map(r => DEPT_DISPLAY_MAP[r.department_label] || r.department_label);
  const highCounts = data.high_dept.map(r => r.cnt);

  const ctx5 = document.getElementById('highPrioChart')?.getContext('2d');
  if (ctx5) {
    charts.highPrio = new Chart(ctx5, {
      type: 'bar',
      data: {
        labels: highLabels,
        datasets: [{
          label: 'High Priority',
          data: highCounts,
          backgroundColor: COLORS.red + 'CC',
          borderColor: COLORS.red,
          borderWidth: 2,
          borderRadius: 8,
          borderSkipped: false,
        }],
      },
      options: {
        responsive: true,
        maintainAspectRatio: true,
        animation: { duration: 1000 },
        plugins: { legend: { display: false } },
        scales: {
          x: { grid: { display: false }, ticks: { font: { size: 11 } } },
          y: {
            beginAtZero: true,
            grid: { color: 'rgba(0,0,0,0.05)' },
            ticks: { stepSize: 1, precision: 0 },
          },
        },
      },
    });
  }

  // ── 6. Resolution Rate (horizontal bar) ──
  // Need per-dept solved/total from dept + status data combination
  const ctx6 = document.getElementById('resolutionChart')?.getContext('2d');
  if (ctx6 && data.dept.length) {
    // If we don't have resolution data, show dept data as horizontal bars
    charts.resolution = new Chart(ctx6, {
      type: 'bar',
      data: {
        labels: deptLabels,
        datasets: [{
          label: 'Total Complaints',
          data: deptCounts,
          backgroundColor: DEPT_COLORS.map(c => c + 'BB'),
          borderColor: DEPT_COLORS,
          borderWidth: 2,
          borderRadius: 8,
          borderSkipped: false,
        }],
      },
      options: {
        indexAxis: 'y',
        responsive: true,
        maintainAspectRatio: true,
        animation: { duration: 1000 },
        plugins: { legend: { display: false } },
        scales: {
          x: {
            beginAtZero: true,
            grid: { color: 'rgba(0,0,0,0.05)' },
            ticks: { stepSize: 1, precision: 0 },
          },
          y: { grid: { display: false }, ticks: { font: { size: 11 } } },
        },
      },
    });
  }
}

// ── Department Summary Table ──
function buildSummaryTable(data) {
  const tbody = document.getElementById('deptSummaryBody');
  if (!tbody) return;

  if (!data.dept.length) {
    tbody.innerHTML = '<tr><td colspan="6" class="text-center" style="padding:2rem;color:var(--text-muted)">No complaint data available yet.</td></tr>';
    return;
  }

  const statusCounts = {};
  // We only have overall status, not per-dept breakdown from this API
  // So we'll show total and use dept data
  tbody.innerHTML = data.dept.map((row, i) => {
    const name = DEPT_DISPLAY_MAP[row.department_label] || row.department_label;
    const total = row.cnt;
    return `
      <tr>
        <td style="font-weight:600;font-size:0.875rem">
          <span style="width:10px;height:10px;border-radius:50%;background:${DEPT_COLORS[i % DEPT_COLORS.length]};display:inline-block;margin-right:8px"></span>
          ${name}
        </td>
        <td style="font-weight:700;color:var(--primary)">${total}</td>
        <td>—</td>
        <td>—</td>
        <td>—</td>
        <td>—</td>
      </tr>
    `;
  }).join('');
}

// ── Update KPIs ──
function updateKPIs(summary) {
  const animate = (id, val) => {
    const el = document.getElementById(id);
    if (!el) return;
    let start = null;
    const step = ts => {
      if (!start) start = ts;
      const progress = Math.min((ts - start) / 800, 1);
      el.textContent = Math.round(progress * val);
      if (progress < 1) requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  };
  animate('kpi-total',   summary.total         || 0);
  animate('kpi-solved',  summary.solved         || 0);
  animate('kpi-pending', summary.pending        || 0);
  animate('kpi-high',    summary.high_priority  || 0);
}

// ── Fetch & Render ──
async function fetchAnalytics() {
  try {
    const res  = await fetch('/api/analytics');
    const data = await res.json();
    updateKPIs(data.summary);
    buildCharts(data);
    buildSummaryTable(data);
  } catch (err) {
    console.error('Analytics fetch failed:', err);
  }
}

async function refreshAnalytics() {
  const icon = document.getElementById('refreshIcon');
  if (icon) icon.classList.add('spinning');
  await fetchAnalytics();
  setTimeout(() => icon && icon.classList.remove('spinning'), 600);
}

// ── Init ──
document.addEventListener('DOMContentLoaded', fetchAnalytics);
