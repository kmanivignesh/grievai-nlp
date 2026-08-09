/* dashboard.js — Department dashboard: filters, status updates, modal */

'use strict';

// ── All complaint rows from the table ──
let currentModalId = null;

// ── Toast ──
function showToast(message, type = 'info') {
  const container = document.getElementById('toastContainer');
  if (!container) return;
  const icons  = { success: 'fa-circle-check', error: 'fa-circle-xmark', info: 'fa-circle-info', warning: 'fa-triangle-exclamation' };
  const colors = { success: 'var(--green)', error: 'var(--red)', info: 'var(--primary)', warning: 'var(--orange)' };
  const el = document.createElement('div');
  el.className = `toast-custom ${type}`;
  el.innerHTML = `
    <i class="fa-solid ${icons[type]}" style="color:${colors[type]};font-size:1.1rem"></i>
    <div style="flex:1">${message}</div>
    <i class="fa-solid fa-xmark" onclick="this.closest('.toast-custom').remove()" style="cursor:pointer;opacity:0.5"></i>
  `;
  container.appendChild(el);
  setTimeout(() => el.remove(), 4000);
}

// ── Section navigation ──
function showSection(name) {
  document.getElementById('section-overview').style.display   = name === 'overview'   ? 'block' : 'none';
  document.getElementById('section-complaints').style.display = name === 'complaints' ? 'block' : 'none';

  // Update sidebar active state
  document.querySelectorAll('.sidebar-nav-item').forEach(el => el.classList.remove('active'));
  if (name === 'overview')   document.querySelector('.sidebar-nav-item:first-child').classList.add('active');
  if (name === 'complaints') document.querySelectorAll('.sidebar-nav-item')[1].classList.add('active');
}

// ── Filters ──
function applyFilters() {
  const priority = document.getElementById('filterPriority')?.value || '';
  const status   = document.getElementById('filterStatus')?.value   || '';
  const search   = (document.getElementById('searchInput')?.value   || '').toLowerCase();

  const rows = document.querySelectorAll('#complaintsBody tr[data-id]');
  let visible = 0;

  rows.forEach(row => {
    const rowPriority = row.dataset.priority || '';
    const rowStatus   = row.dataset.status   || '';
    const rowId       = (row.dataset.id      || '').toLowerCase();
    const rowText     = (row.dataset.text    || '').toLowerCase();

    const matchPriority = !priority || rowPriority === priority;
    const matchStatus   = !status   || rowStatus   === status;
    const matchSearch   = !search   || rowId.includes(search) || rowText.includes(search);

    const show = matchPriority && matchStatus && matchSearch;
    row.style.display = show ? '' : 'none';
    if (show) visible++;
  });

  const rowCount = document.getElementById('rowCount');
  if (rowCount) rowCount.textContent = visible;
}

function filterByStatus(status) {
  showSection('complaints');
  const sel = document.getElementById('filterStatus');
  if (sel) { sel.value = status; applyFilters(); }
}

function filterByPriority(priority) {
  showSection('complaints');
  const sel = document.getElementById('filterPriority');
  if (sel) { sel.value = priority; applyFilters(); }
}

function clearFilters() {
  const fp = document.getElementById('filterPriority');
  const fs = document.getElementById('filterStatus');
  const si = document.getElementById('searchInput');
  if (fp) fp.value = '';
  if (fs) fs.value = '';
  if (si) si.value = '';
  applyFilters();
}

// ── Status update ──
async function updateStatus(complaintId, newStatus) {
  try {
    const res = await fetch('/update_status', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ complaint_id: complaintId, status: newStatus }),
    });
    if (!res.ok) throw new Error('Failed to update');
    const data = await res.json();

    // Update badge in table
    const badge = document.getElementById(`status-${complaintId}`);
    if (badge) {
      const classMap = {
        'Pending':     'badge-pending',
        'In Progress': 'badge-inprogress',
        'Solved':      'badge-solved',
      };
      badge.className = `badge-status ${classMap[newStatus] || 'badge-pending'}`;
      badge.textContent = newStatus;
    }

    // Update row dataset
    const row = document.querySelector(`tr[data-id="${complaintId}"]`);
    if (row) row.dataset.status = newStatus;

    showToast(`✓ Complaint ${complaintId} marked as "${newStatus}"`, 'success');
  } catch (err) {
    showToast('Error updating status: ' + err.message, 'error');
  }
}

async function updateStatusModal(newStatus) {
  if (!currentModalId) return;
  await updateStatus(currentModalId, newStatus);

  // Update modal status badge
  const modalStatusEl = document.getElementById('modal-status');
  if (modalStatusEl) {
    const classMap = {
      'Pending':     'badge-pending',
      'In Progress': 'badge-inprogress',
      'Solved':      'badge-solved',
    };
    modalStatusEl.innerHTML = `<span class="badge-status ${classMap[newStatus]}">${newStatus}</span>`;
  }
}

// ── Complaint Detail Modal ──
function showComplaintModal(id, name, text, priority, status, timestamp, location, email) {
  currentModalId = id;

  document.getElementById('modal-id').textContent      = id;
  document.getElementById('modal-name').textContent    = name;
  document.getElementById('modal-text').textContent    = text;
  document.getElementById('modal-email').textContent   = email  || 'N/A';
  document.getElementById('modal-location').textContent = location || 'N/A';

  const prioEl = document.getElementById('modal-priority');
  if (prioEl) {
    const map = { High: 'badge-high', Medium: 'badge-medium', Low: 'badge-low' };
    prioEl.innerHTML = `<span class="badge-priority ${map[priority] || 'badge-low'}"><i class="fa-solid fa-circle" style="font-size:0.5rem"></i> ${priority}</span>`;
  }

  const statusEl = document.getElementById('modal-status');
  if (statusEl) {
    const classMap = { 'Pending': 'badge-pending', 'In Progress': 'badge-inprogress', 'Solved': 'badge-solved' };
    statusEl.innerHTML = `<span class="badge-status ${classMap[status]}">${status}</span>`;
  }

  new bootstrap.Modal(document.getElementById('complaintModal')).show();
}

// ── Sidebar mobile ──
function openSidebar() {
  document.getElementById('sidebar').classList.add('open');
  document.getElementById('sidebarOverlay').classList.add('show');
}

function closeSidebar() {
  document.getElementById('sidebar').classList.remove('open');
  document.getElementById('sidebarOverlay').classList.remove('show');
}

// ── Init ──
document.addEventListener('DOMContentLoaded', () => {
  // Run initial filter count
  applyFilters();

  // Animate stat numbers
  document.querySelectorAll('.stat-value').forEach(el => {
    const target = parseInt(el.textContent) || 0;
    el.textContent = '0';
    let start = null;
    const step = ts => {
      if (!start) start = ts;
      const progress = Math.min((ts - start) / 800, 1);
      el.textContent = Math.round(progress * target);
      if (progress < 1) requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  });
});
