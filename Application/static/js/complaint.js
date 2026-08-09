/* complaint.js — Handles complaint form submission and AI result rendering */

'use strict';

// ── Utilities ──
function showToast(message, type = 'info') {
  const container = document.getElementById('toastContainer');
  if (!container) return;
  const icons = { success: 'fa-circle-check', error: 'fa-circle-xmark', info: 'fa-circle-info' };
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

function setLoading(active) {
  const overlay = document.getElementById('loadingOverlay');
  const btn = document.getElementById('analyzeBtn');
  if (overlay) overlay.classList.toggle('active', active);
  if (btn) {
    const btnText   = btn.querySelector('.btn-text');
    const spinner   = btn.querySelector('.spinner-border');
    const loadLabel = btn.querySelector('.loading-label');
    btn.disabled = active;
    if (btnText)   btnText.style.display   = active ? 'none'         : 'inline';
    if (spinner)   spinner.style.display   = active ? 'inline-block' : 'none';
    if (loadLabel) loadLabel.style.display = active ? 'inline'       : 'none';
  }
}

// ── Character counter ──
function updateCharCount(el) {
  const counter = document.getElementById('charCount');
  if (counter) counter.textContent = el.value.length;
}

// ── Image upload ──
function handleImageUpload(event) {
  const file = event.target.files[0];
  if (!file) return;
  const placeholder = document.getElementById('uploadPlaceholder');
  const preview     = document.getElementById('uploadPreview');
  const img         = document.getElementById('previewImg');
  const name        = document.getElementById('fileName');
  const reader      = new FileReader();
  reader.onload = e => {
    img.src = e.target.result;
    name.textContent = file.name;
    placeholder.style.display = 'none';
    preview.style.display     = 'block';
  };
  reader.readAsDataURL(file);
}

// Drag and drop
const uploadZone = document.getElementById('uploadZone');
if (uploadZone) {
  uploadZone.addEventListener('dragover',  e => { e.preventDefault(); uploadZone.classList.add('drag-over'); });
  uploadZone.addEventListener('dragleave', e => { uploadZone.classList.remove('drag-over'); });
  uploadZone.addEventListener('drop',      e => {
    e.preventDefault();
    uploadZone.classList.remove('drag-over');
    const files = e.dataTransfer.files;
    if (files.length) {
      document.getElementById('image').files = files;
      handleImageUpload({ target: { files } });
    }
  });
}

// ── Priority helpers ──
const PRIORITY_COLORS = {
  High:   { icon: 'fa-fire',        bg: 'var(--red-light)',    color: 'var(--red)',    barClass: 'high'   },
  Medium: { icon: 'fa-gauge',       bg: 'var(--orange-light)', color: 'var(--orange)', barClass: 'medium' },
  Low:    { icon: 'fa-gauge-simple',bg: 'var(--green-light)',  color: 'var(--green)',  barClass: 'low'    },
};

// ── Animated number counter ──
function animateNumber(el, target, duration = 800) {
  const start = Date.now();
  const tick = () => {
    const progress = Math.min((Date.now() - start) / duration, 1);
    el.textContent = Math.round(progress * target) + '%';
    if (progress < 1) requestAnimationFrame(tick);
  };
  requestAnimationFrame(tick);
}

// ── Render result ──
function renderResult(data) {
  const container = document.getElementById('resultContainer');
  const infoCard  = document.getElementById('infoCard');

  // Hide info card, show results
  if (infoCard)  infoCard.style.display = 'none';
  if (container) container.classList.add('show');

  // Complaint ID
  const idEl = document.getElementById('resultId');
  if (idEl) idEl.textContent = data.complaint_id;

  const trackLink = document.getElementById('trackLink');
  if (trackLink) trackLink.href = `/complaint_status?id=${data.complaint_id}`;

  // Department
  const deptEl  = document.getElementById('resultDept');
  const deptBar = document.getElementById('deptConfBar');
  const deptTxt = document.getElementById('deptConfText');
  if (deptEl)  deptEl.textContent  = data.department;
  if (deptTxt) deptTxt.textContent = data.department_confidence.toFixed(1) + '%';
  if (deptBar) {
    deptBar.style.width = '0%';
    setTimeout(() => { deptBar.style.width = data.department_confidence + '%'; }, 300);
  }

  // Priority
  const prio   = data.priority;
  const prioC  = PRIORITY_COLORS[prio] || PRIORITY_COLORS.Medium;
  const prioEl = document.getElementById('resultPriority');
  const prioBadge = document.getElementById('priorityBadge');
  const prioIcon  = document.getElementById('prioIcon');
  const prioBar   = document.getElementById('prioConfBar');
  const prioTxt   = document.getElementById('prioConfText');

  if (prioEl)   prioEl.textContent  = prio;
  if (prioBadge) {
    prioBadge.className  = `badge-priority badge-${prio.toLowerCase()}`;
    prioBadge.innerHTML  = `<i class="fa-solid ${prioC.icon}"></i> ${prio}`;
  }
  if (prioIcon) {
    prioIcon.style.background = prioC.bg;
    prioIcon.style.color      = prioC.color;
    prioIcon.innerHTML        = `<i class="fa-solid ${prioC.icon}"></i>`;
  }
  if (prioTxt) {
    prioTxt.style.color  = prioC.color;
    prioTxt.textContent  = data.priority_confidence.toFixed(1) + '%';
  }
  if (prioBar) {
    prioBar.className = `progress-fill ${prio.toLowerCase()}`;
    prioBar.style.width = '0%';
    setTimeout(() => { prioBar.style.width = data.priority_confidence + '%'; }, 500);
  }

  // Timestamp
  const timeEl = document.getElementById('resultTime');
  if (timeEl) timeEl.textContent = new Date().toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit' });

  // Scroll into view
  container.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
}

// ── Form submit ──
document.addEventListener('DOMContentLoaded', () => {
  const form = document.getElementById('complaintForm');
  if (!form) return;

  form.addEventListener('submit', async function(e) {
    e.preventDefault();

    const text = document.getElementById('complaint_text')?.value?.trim();
    if (!text || text.length < 10) {
      showToast('Please enter a more detailed complaint description (minimum 10 characters).', 'error');
      return;
    }

    const name = document.getElementById('citizen_name')?.value?.trim();
    if (!name) {
      showToast('Please enter your name.', 'error');
      return;
    }

    setLoading(true);

    try {
      const formData = new FormData(form);
      const response = await fetch('/submit_complaint', {
        method: 'POST',
        body: formData,
      });

      if (!response.ok) {
        const err = await response.json();
        throw new Error(err.error || 'Server error');
      }

      const data = await response.json();
      renderResult(data);
      showToast(`Complaint submitted! ID: ${data.complaint_id}`, 'success');
      form.reset();
      document.getElementById('charCount').textContent = '0';
      // Reset image upload
      const placeholder = document.getElementById('uploadPlaceholder');
      const preview     = document.getElementById('uploadPreview');
      if (placeholder) placeholder.style.display = 'block';
      if (preview)     preview.style.display     = 'none';

    } catch (err) {
      showToast('Error: ' + err.message, 'error');
    } finally {
      setLoading(false);
    }
  });
});
