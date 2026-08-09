/* complaint_status.js — Complaint tracking portal */

'use strict';

const PRIORITY_MAP = {
  High:   { badge: 'badge-high',   icon: 'fa-fire',         bg: 'var(--red-light)',    color: 'var(--red)'   },
  Medium: { badge: 'badge-medium', icon: 'fa-gauge',        bg: 'var(--orange-light)', color: 'var(--orange)'},
  Low:    { badge: 'badge-low',    icon: 'fa-gauge-simple', bg: 'var(--green-light)',  color: 'var(--green)' },
};

const STATUS_MAP = {
  'Pending':     { cls: 'badge-pending',     label: 'Pending Review' },
  'In Progress': { cls: 'badge-inprogress',  label: 'In Progress'   },
  'Solved':      { cls: 'badge-solved',      label: 'Solved'        },
};

// ── Toast ──
function showToast(message, type = 'info') {
  const container = document.getElementById('toastContainer');
  if (!container) return;
  const icons  = { success: 'fa-circle-check', error: 'fa-circle-xmark', info: 'fa-circle-info' };
  const colors = { success: 'var(--green)', error: 'var(--red)', info: 'var(--primary)' };
  const el = document.createElement('div');
  el.className = `toast-custom ${type}`;
  el.innerHTML = `
    <i class="fa-solid ${icons[type]}" style="color:${colors[type]};font-size:1.1rem"></i>
    <div style="flex:1">${message}</div>
    <i class="fa-solid fa-xmark" onclick="this.closest('.toast-custom').remove()" style="cursor:pointer;opacity:0.5"></i>
  `;
  container.appendChild(el);
  setTimeout(() => el.remove(), 5000);
}

// ── Build status timeline ──
function buildTimeline(status) {
  const steps = [
    { key: 'Submitted',    label: 'Complaint Submitted',           desc: 'Your complaint was received by the system.' },
    { key: 'Pending',      label: 'Under Department Review',       desc: 'The complaint has been routed and is being reviewed.' },
    { key: 'In Progress',  label: 'Resolution In Progress',        desc: 'The department is actively working on this issue.' },
    { key: 'Solved',       label: 'Issue Resolved',                desc: 'The complaint has been successfully resolved.' },
  ];

  const reached = {
    'Pending':     ['Submitted', 'Pending'],
    'In Progress': ['Submitted', 'Pending', 'In Progress'],
    'Solved':      ['Submitted', 'Pending', 'In Progress', 'Solved'],
  };

  const doneSteps = reached[status] || ['Submitted'];

  const container = document.getElementById('statusTimeline');
  if (!container) return;

  container.innerHTML = steps.map(step => {
    const done    = doneSteps.includes(step.key);
    const current = step.key === status || (step.key === 'Submitted');
    return `
      <div class="timeline-item">
        <div class="timeline-dot ${done ? 'done' : 'pending'}"></div>
        <div>
          <div style="font-weight:${done ? '700' : '500'};font-size:0.9rem;color:${done ? 'var(--text)' : 'var(--text-muted)'}">
            ${step.label}
            ${step.key === status ? '<span style="background:var(--primary-light);color:var(--primary);padding:2px 8px;border-radius:50px;font-size:0.7rem;font-weight:700;margin-left:8px">Current</span>' : ''}
          </div>
          <div style="font-size:0.8rem;color:var(--text-muted);margin-top:2px">${step.desc}</div>
        </div>
      </div>
    `;
  }).join('');
}

// ── Render complaint data ──
function renderComplaint(data) {
  // Show result section
  document.getElementById('trackResult').classList.add('show');
  document.getElementById('errorState').style.display = 'none';

  // ID & date
  document.getElementById('tr-id').textContent = data.complaint_id;
  document.getElementById('tr-date').textContent =
    data.timestamp
      ? 'Submitted: ' + new Date(data.timestamp).toLocaleString('en-IN', {
          year: 'numeric', month: 'short', day: 'numeric',
          hour: '2-digit', minute: '2-digit'
        })
      : '';

  // Status badge
  const statusInfo = STATUS_MAP[data.status] || STATUS_MAP['Pending'];
  const statusBadge = document.getElementById('tr-status-badge');
  if (statusBadge) {
    statusBadge.innerHTML = `<span class="badge-status ${statusInfo.cls}" style="font-size:0.875rem;padding:0.4rem 1rem">${statusInfo.label}</span>`;
  }

  // Citizen info
  document.getElementById('tr-name').textContent     = data.citizen_name || '—';
  document.getElementById('tr-location').textContent = data.location      || 'Not specified';

  // Department
  document.getElementById('tr-dept').textContent      = data.department_label || '—';
  const deptConf = data.department_confidence
    ? `Confidence: ${parseFloat(data.department_confidence).toFixed(1)}%`
    : '';
  document.getElementById('tr-dept-conf').textContent = deptConf;

  // Priority
  const prio     = data.priority || 'Low';
  const prioInfo = PRIORITY_MAP[prio] || PRIORITY_MAP.Low;

  const prioBadge = document.getElementById('tr-priority-badge');
  if (prioBadge) {
    prioBadge.innerHTML = `<span class="badge-priority ${prioInfo.badge}"><i class="fa-solid ${prioInfo.icon}"></i> ${prio}</span>`;
  }

  const prioIcon = document.getElementById('tr-prio-icon');
  if (prioIcon) {
    prioIcon.style.background = prioInfo.bg;
    prioIcon.style.color      = prioInfo.color;
    prioIcon.innerHTML        = `<i class="fa-solid ${prioInfo.icon}"></i>`;
  }

  const prioConf = data.priority_confidence
    ? `Confidence: ${parseFloat(data.priority_confidence).toFixed(1)}%`
    : '';
  document.getElementById('tr-prio-conf').textContent = prioConf;

  // Text
  document.getElementById('tr-text').textContent = data.complaint_text || '—';

  // Timeline
  buildTimeline(data.status);

  // Scroll
  document.getElementById('trackResult').scrollIntoView({ behavior: 'smooth', block: 'start' });
}

// ── Track complaint ──
async function trackComplaint() {
  const input = document.getElementById('complaintIdInput');
  const cid   = input?.value?.trim();

  if (!cid) {
    showToast('Please enter a Complaint ID.', 'error');
    return;
  }

  const btn = document.getElementById('trackBtn');
  if (btn) { btn.disabled = true; btn.innerHTML = '<span class="spinner-border spinner-border-sm me-1"></span>'; }

  document.getElementById('trackResult').classList.remove('show');
  document.getElementById('errorState').style.display = 'none';

  try {
    const res = await fetch(`/track_complaint?complaint_id=${encodeURIComponent(cid)}`);
    if (res.status === 404) {
      document.getElementById('errorState').style.display = 'block';
      document.getElementById('errorState').scrollIntoView({ behavior: 'smooth' });
      return;
    }
    if (!res.ok) throw new Error('Server error');
    const data = await res.json();
    renderComplaint(data);
    showToast('Complaint found!', 'success');
  } catch (err) {
    showToast('Error: ' + err.message, 'error');
    document.getElementById('errorState').style.display = 'block';
  } finally {
    if (btn) { btn.disabled = false; btn.innerHTML = '<i class="fa-solid fa-search me-1"></i>Track'; }
  }
}

// ── Init: check URL param ──
document.addEventListener('DOMContentLoaded', () => {
  const params = new URLSearchParams(window.location.search);
  const id     = params.get('id');
  if (id) {
    const input = document.getElementById('complaintIdInput');
    if (input) input.value = id;
    trackComplaint();
  }
});
