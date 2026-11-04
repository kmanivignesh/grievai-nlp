/* complaint.js — Handles complaint form submission and AI result rendering */

'use strict';

// ── Voice Recording Variables ──
let mediaRecorder = null;
let audioChunks = [];
let recordingTimer = null;
let recordingSeconds = 0;
let voiceModalInstance = null;
let currentTranscript = '';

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

// ── Fetch RAG response preview (NEW) ──
async function fetchRagResponse(complaintData) {
  const ragCard = document.getElementById('ragResponseCard');
  const ragLoading = document.getElementById('ragLoading');
  const ragContent = document.getElementById('ragContent');
  const ragError = document.getElementById('ragError');

  if (!ragCard) return;

  // Show RAG card and loading state
  ragCard.style.display = 'block';
  if (ragLoading) ragLoading.style.display = 'block';
  if (ragContent) ragContent.style.display = 'none';
  if (ragError) ragError.style.display = 'none';

  try {
    const response = await fetch('/rag_assist', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        complaint_text: complaintData.complaint_text || document.getElementById('complaint_text')?.value,
        department: complaintData.department,
        priority: complaintData.priority,
        citizen_name: complaintData.citizen_name || document.getElementById('citizen_name')?.value || 'Citizen',
      }),
    });

    if (!response.ok) throw new Error('RAG service unavailable');

    const data = await response.json();

    // Hide loading, show content
    if (ragLoading) ragLoading.style.display = 'none';
    if (ragContent) ragContent.style.display = 'block';

    // Provider badge
    const providerBadge = document.getElementById('ragProviderBadge');
    if (providerBadge) {
      const providerIcons = {
        'gemini': '<i class="fa-solid fa-sparkles me-1"></i>Gemini AI',
        'groq': '<i class="fa-solid fa-bolt me-1"></i>Groq AI',
        'openai': '<i class="fa-solid fa-brain me-1"></i>OpenAI',
        'template': '<i class="fa-solid fa-file-lines me-1"></i>Template',
      };
      providerBadge.innerHTML = providerIcons[data.provider] || 'AI Generated';
    }

    // Faithfulness badge
    const faithfulBadge = document.getElementById('ragFaithfulBadge');
    if (faithfulBadge) {
      if (data.faithfulness_ok) {
        faithfulBadge.innerHTML = '<i class="fa-solid fa-circle-check" style="color:var(--green)"></i> Verified';
      } else {
        faithfulBadge.innerHTML = '<i class="fa-solid fa-triangle-exclamation" style="color:var(--orange)"></i> Review needed';
        faithfulBadge.title = data.faithfulness_note;
      }
    }

    // Response text
    const responseText = document.getElementById('ragResponseText');
    if (responseText) {
      responseText.textContent = data.draft_response;
    }

    // Sources
    const sourcesDiv = document.getElementById('ragSources');
    const sourcesList = document.getElementById('ragSourcesList');
    if (data.sources_used && data.sources_used.length > 0 && sourcesDiv && sourcesList) {
      sourcesDiv.style.display = 'block';
      sourcesList.innerHTML = '';
      
      const sourceLabels = {
        'policy.txt': 'Policy Document',
        'faq.txt': 'FAQ',
        'resolution_templates.txt': 'Resolution Template',
        'resolved_cases.txt': 'Past Cases',
      };

      data.sources_used.forEach(source => {
        const chip = document.createElement('span');
        chip.style.cssText = 'background:#E0E7FF;color:#4F46E5;padding:0.25rem 0.6rem;border-radius:12px;font-size:0.7rem;font-weight:600';
        chip.innerHTML = `<i class="fa-solid fa-file-lines me-1"></i>${sourceLabels[source] || source}`;
        sourcesList.appendChild(chip);
      });
    }

    // Smooth scroll to RAG card
    setTimeout(() => {
      ragCard.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }, 300);

  } catch (err) {
    console.error('RAG fetch error:', err);
    if (ragLoading) ragLoading.style.display = 'none';
    if (ragError) ragError.style.display = 'block';
  }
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
      
      // Fetch RAG response preview (NEW)
      fetchRagResponse(data);
      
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

// ── Voice Recording Functions ──

function toggleVoiceModal() {
  const modalEl = document.getElementById('voiceModal');
  if (!modalEl) return;
  
  if (!voiceModalInstance) {
    voiceModalInstance = new bootstrap.Modal(modalEl);
  }
  
  // Reset states
  resetVoiceModal();
  voiceModalInstance.show();
}

function resetVoiceModal() {
  // Reset UI states
  document.getElementById('voiceIdleState').style.display = 'block';
  document.getElementById('voiceRecordingState').style.display = 'none';
  document.getElementById('voiceProcessingState').style.display = 'none';
  document.getElementById('voiceResultState').style.display = 'none';
  
  document.getElementById('startRecordBtn').style.display = 'inline-flex';
  document.getElementById('stopRecordBtn').style.display = 'none';
  document.getElementById('useTranscriptBtn').style.display = 'none';
  
  // Reset data
  audioChunks = [];
  recordingSeconds = 0;
  currentTranscript = '';
  
  if (recordingTimer) {
    clearInterval(recordingTimer);
    recordingTimer = null;
  }
}

async function startRecording() {
  try {
    // Request microphone permission
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    
    // Create MediaRecorder
    mediaRecorder = new MediaRecorder(stream);
    audioChunks = [];
    
    mediaRecorder.ondataavailable = (event) => {
      if (event.data.size > 0) {
        audioChunks.push(event.data);
      }
    };
    
    mediaRecorder.onstop = async () => {
      // Stop all tracks
      stream.getTracks().forEach(track => track.stop());
      
      // Create blob and upload
      const audioBlob = new Blob(audioChunks, { type: 'audio/webm' });
      await uploadAndTranscribe(audioBlob);
    };
    
    // Start recording
    mediaRecorder.start();
    recordingSeconds = 0;
    
    // Update UI
    document.getElementById('voiceIdleState').style.display = 'none';
    document.getElementById('voiceRecordingState').style.display = 'block';
    document.getElementById('startRecordBtn').style.display = 'none';
    document.getElementById('stopRecordBtn').style.display = 'inline-flex';
    
    // Start timer
    updateRecordingTimer();
    recordingTimer = setInterval(updateRecordingTimer, 1000);
    
  } catch (err) {
    console.error('Microphone access error:', err);
    showToast('Could not access microphone. Please grant permission and try again.', 'error');
  }
}

function updateRecordingTimer() {
  recordingSeconds++;
  const minutes = Math.floor(recordingSeconds / 60);
  const seconds = recordingSeconds % 60;
  const timerEl = document.getElementById('recordingTimer');
  if (timerEl) {
    timerEl.textContent = `${String(minutes).padStart(2, '0')}:${String(seconds).padStart(2, '0')}`;
  }
}

function stopRecording() {
  if (mediaRecorder && mediaRecorder.state !== 'inactive') {
    mediaRecorder.stop();
    
    if (recordingTimer) {
      clearInterval(recordingTimer);
      recordingTimer = null;
    }
    
    // Show processing state
    document.getElementById('voiceRecordingState').style.display = 'none';
    document.getElementById('voiceProcessingState').style.display = 'block';
    document.getElementById('stopRecordBtn').style.display = 'none';
  }
}

async function uploadAndTranscribe(audioBlob) {
  const language = document.getElementById('voiceLanguage')?.value || 'hi';
  
  // Create FormData
  const formData = new FormData();
  formData.append('audio', audioBlob, 'recording.webm');
  formData.append('language', language);
  
  try {
    const response = await fetch('/api/voice/transcribe', {
      method: 'POST',
      body: formData,
    });
    
    if (!response.ok) {
      throw new Error('Transcription failed');
    }
    
    const data = await response.json();
    
    if (data.success && data.text) {
      currentTranscript = data.text;
      displayTranscript(data.text, data.detected_language);
    } else {
      throw new Error('No text transcribed');
    }
    
  } catch (err) {
    console.error('Transcription error:', err);
    showToast('Could not transcribe audio. Please try again or type manually.', 'error');
    
    // Show error and reset
    document.getElementById('voiceProcessingState').style.display = 'none';
    document.getElementById('voiceIdleState').style.display = 'block';
    document.getElementById('startRecordBtn').style.display = 'inline-flex';
  }
}

function displayTranscript(text, detectedLang) {
  // Hide processing, show result
  document.getElementById('voiceProcessingState').style.display = 'none';
  document.getElementById('voiceResultState').style.display = 'block';
  document.getElementById('useTranscriptBtn').style.display = 'inline-flex';
  
  // Display transcript
  const transcriptEl = document.getElementById('voiceTranscript');
  if (transcriptEl) {
    transcriptEl.textContent = text;
  }
  
  showToast('Audio transcribed successfully!', 'success');
}

function useTranscript() {
  // Insert transcript into complaint textarea
  const textarea = document.getElementById('complaint_text');
  if (textarea && currentTranscript) {
    // If textarea already has content, append with newline
    if (textarea.value.trim()) {
      textarea.value += '\n\n' + currentTranscript;
    } else {
      textarea.value = currentTranscript;
    }
    
    // Update character count
    updateCharCount(textarea);
    
    // Close modal
    if (voiceModalInstance) {
      voiceModalInstance.hide();
    }
    
    showToast('Voice input added to complaint form', 'success');
  }
}

// Close modal cleanup
document.addEventListener('DOMContentLoaded', () => {
  const modalEl = document.getElementById('voiceModal');
  if (modalEl) {
    modalEl.addEventListener('hidden.bs.modal', () => {
      // Clean up on close
      if (mediaRecorder && mediaRecorder.state !== 'inactive') {
        mediaRecorder.stop();
      }
      resetVoiceModal();
    });
  }
});
