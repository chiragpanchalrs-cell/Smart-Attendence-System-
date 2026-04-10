/* ============================================================
   SMART ATTENDANCE SYSTEM — Global Scripts
   ============================================================ */

/* ─── Flash message auto-dismiss ─── */
document.addEventListener('DOMContentLoaded', () => {
  const flashes = document.querySelectorAll('.flash');
  flashes.forEach(flash => {
    const closeBtn = flash.querySelector('.flash-close');
    if (closeBtn) {
      closeBtn.addEventListener('click', () => dismissFlash(flash));
    }
    // Auto-dismiss after 5 seconds
    setTimeout(() => dismissFlash(flash), 5000);
  });
});

function dismissFlash(el) {
  el.style.transition = 'opacity 0.3s, transform 0.3s';
  el.style.opacity = '0';
  el.style.transform = 'translateY(-6px)';
  setTimeout(() => el.remove(), 300);
}

/* ─── Attendance Table Search ─── */
function initSearch() {
  const searchInput = document.getElementById('searchInput');
  if (!searchInput) return;

  searchInput.addEventListener('input', () => {
    const query = searchInput.value.toLowerCase().trim();
    const rows = document.querySelectorAll('#attendanceTable tbody tr.data-row');
    let visibleCount = 0;

    rows.forEach(row => {
      const nameCell = row.querySelector('.name-text');
      const text = nameCell ? nameCell.textContent.toLowerCase() : row.textContent.toLowerCase();
      const match = text.includes(query);
      row.style.display = match ? '' : 'none';
      if (match) visibleCount++;
    });

    // Show/hide empty state
    const emptyRow = document.getElementById('emptyRow');
    if (emptyRow) {
      emptyRow.style.display = visibleCount === 0 ? '' : 'none';
    }

    // Update count badge
    const countBadge = document.getElementById('rowCount');
    if (countBadge) {
      countBadge.textContent = visibleCount;
    }
  });
}

/* ─── CSV Download ─── */
function downloadCSV() {
  const rows = document.querySelectorAll('#attendanceTable tbody tr.data-row');
  if (rows.length === 0) {
    showToast('No data to export.', 'error');
    return;
  }

  const headers = ['Name', 'Date', 'Time'];
  const csvRows = [headers.join(',')];

  rows.forEach(row => {
    if (row.style.display === 'none') return;
    const cells = row.querySelectorAll('td');
    const name  = cells[0]?.querySelector('.name-text')?.textContent.trim() || '';
    const date  = cells[1]?.textContent.trim() || '';
    const time  = cells[2]?.textContent.trim() || '';
    csvRows.push([`"${name}"`, `"${date}"`, `"${time}"`].join(','));
  });

  const blob = new Blob([csvRows.join('\n')], { type: 'text/csv;charset=utf-8;' });
  const url  = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = `attendance_${new Date().toISOString().split('T')[0]}.csv`;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(url);

  showToast('Attendance exported successfully!', 'success');
}

/* ─── Camera Controls ─── */
let cameraRunning = false;

function initCamera() {
  const videoEl = document.getElementById('cameraFeed');
  const loadingEl = document.getElementById('cameraLoading');
  const statusBadge = document.getElementById('cameraStatus');
  const toggleBtn = document.getElementById('toggleCamera');

  if (!videoEl) return;

  // Show loading overlay initially, hide once image loads
  if (loadingEl) {
    videoEl.addEventListener('load', () => {
      loadingEl.classList.add('hidden');
      cameraRunning = true;
      updateCameraUI();
    });
    videoEl.addEventListener('error', () => {
      loadingEl.classList.add('hidden');
      cameraRunning = false;
      updateCameraUI();
    });
  }

  if (toggleBtn) {
    toggleBtn.addEventListener('click', toggleCamera);
  }

  function updateCameraUI() {
    if (statusBadge) {
      statusBadge.className = 'camera-status-badge ' + (cameraRunning ? 'live' : 'offline');
      statusBadge.querySelector('.status-text').textContent = cameraRunning ? 'LIVE' : 'OFFLINE';
    }
    if (toggleBtn) {
      toggleBtn.innerHTML = cameraRunning
        ? '<i class="fas fa-stop-circle"></i> Stop Camera'
        : '<i class="fas fa-play-circle"></i> Start Camera';
      toggleBtn.className = 'btn ' + (cameraRunning ? 'btn-danger' : 'btn-success');
    }
  }

  function toggleCamera() {
    cameraRunning = !cameraRunning;

    if (cameraRunning) {
      videoEl.src = '/video';
      if (loadingEl) loadingEl.classList.remove('hidden');
    } else {
      videoEl.src = '';
      if (loadingEl) loadingEl.classList.add('hidden');
    }
    updateCameraUI();
  }
}

/* ─── Toast Notification ─── */
function showToast(message, type = 'info') {
  const existing = document.querySelector('.toast-notification');
  if (existing) existing.remove();

  const icons = { success: 'fa-check-circle', error: 'fa-exclamation-circle', info: 'fa-info-circle' };
  const toast = document.createElement('div');
  toast.className = `toast-notification toast-${type}`;
  toast.innerHTML = `<i class="fas ${icons[type]}"></i> ${message}`;

  Object.assign(toast.style, {
    position: 'fixed',
    bottom: '24px',
    right: '24px',
    padding: '12px 20px',
    borderRadius: '10px',
    fontSize: '0.875rem',
    display: 'flex',
    alignItems: 'center',
    gap: '8px',
    zIndex: '9999',
    backdropFilter: 'blur(16px)',
    fontFamily: "'DM Sans', sans-serif",
    animation: 'slideUp 0.3s ease',
    boxShadow: '0 8px 32px rgba(0,0,0,0.4)',
  });

  const colors = {
    success: { bg: 'rgba(16,185,129,0.15)', border: 'rgba(16,185,129,0.3)', color: '#6ee7b7' },
    error:   { bg: 'rgba(239,68,68,0.15)',  border: 'rgba(239,68,68,0.3)',  color: '#fca5a5' },
    info:    { bg: 'rgba(59,130,246,0.15)', border: 'rgba(59,130,246,0.3)', color: '#93c5fd' },
  };
  const c = colors[type];
  toast.style.background = c.bg;
  toast.style.border = `1px solid ${c.border}`;
  toast.style.color = c.color;

  // Add keyframe if not present
  if (!document.getElementById('toastKF')) {
    const style = document.createElement('style');
    style.id = 'toastKF';
    style.textContent = '@keyframes slideUp { from { opacity:0; transform:translateY(12px);} to { opacity:1; transform:none;} }';
    document.head.appendChild(style);
  }

  document.body.appendChild(toast);
  setTimeout(() => {
    toast.style.transition = 'opacity 0.3s';
    toast.style.opacity = '0';
    setTimeout(() => toast.remove(), 300);
  }, 3500);
}

/* ─── Animate stats on load ─── */
function animateStats() {
  const values = document.querySelectorAll('.stat-value[data-target]');
  values.forEach(el => {
    const target = parseInt(el.dataset.target, 10);
    const duration = 800;
    const step = target / (duration / 16);
    let current = 0;
    const timer = setInterval(() => {
      current = Math.min(current + step, target);
      el.textContent = Math.floor(current);
      if (current >= target) clearInterval(timer);
    }, 16);
  });
}

/* ─── Init on page load ─── */
document.addEventListener('DOMContentLoaded', () => {
  initCamera();
  initSearch();
  animateStats();
});
