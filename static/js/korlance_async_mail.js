/* KORLANCE Async No-Reload Email Dispatcher + Flying Paper-Plane + Toast Notification */
(function () {
  if (window.__korlanceAsyncMailInit) return;
  window.__korlanceAsyncMailInit = true;

  function ensureStyles() {
    if (document.getElementById('korlanceAsyncMailStyles')) return;
    const style = document.createElement('style');
    style.id = 'korlanceAsyncMailStyles';
    style.textContent = `
      .korlance-toast-stack {
        position: fixed;
        top: 20px;
        right: 20px;
        z-index: 10950;
        display: flex;
        flex-direction: column;
        gap: 10px;
        max-width: min(420px, calc(100vw - 32px));
        pointer-events: none;
      }
      .korlance-toast-card {
        pointer-events: auto;
        display: flex;
        align-items: flex-start;
        gap: 12px;
        padding: 14px 16px;
        border-radius: 14px;
        color: #F8FAFC;
        background: linear-gradient(135deg, rgba(24, 15, 44, 0.96), rgba(43, 18, 86, 0.96));
        border: 1px solid rgba(168, 85, 247, 0.45);
        box-shadow: 0 18px 42px rgba(15, 6, 36, 0.45);
        backdrop-filter: blur(12px);
        transform: translateX(24px) scale(0.96);
        opacity: 0;
        transition: transform 0.28s cubic-bezier(0.16, 1, 0.3, 1), opacity 0.28s ease;
        font-size: 0.875rem;
      }
      .korlance-toast-card.show {
        transform: translateX(0) scale(1);
        opacity: 1;
      }
      .korlance-toast-card.toast-success { border-color: rgba(16, 185, 129, 0.65); }
      .korlance-toast-card.toast-error { border-color: rgba(239, 68, 68, 0.7); }
      .korlance-toast-card.toast-warning { border-color: rgba(245, 158, 11, 0.7); }
      .korlance-toast-icon {
        width: 34px;
        height: 34px;
        border-radius: 10px;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
        font-size: 1rem;
      }
      .toast-success .korlance-toast-icon { background: rgba(16, 185, 129, 0.18); color: #34D399; }
      .toast-error .korlance-toast-icon { background: rgba(239, 68, 68, 0.18); color: #F87171; }
      .toast-warning .korlance-toast-icon { background: rgba(245, 158, 11, 0.18); color: #FBBF24; }
      .korlance-paper-plane-flyer {
        position: fixed;
        z-index: 10990;
        pointer-events: none;
        width: 58px;
        height: 58px;
        filter: drop-shadow(0 12px 24px rgba(124, 58, 237, 0.55));
        will-change: transform, opacity;
      }
      @keyframes korlancePlaneLaunch {
        0% { transform: translate(0, 0) scale(0.7) rotate(-10deg); opacity: 0; }
        18% { transform: translate(6vw, -6vh) scale(1.12) rotate(-18deg); opacity: 1; }
        75% { transform: translate(55vw, -48vh) scale(0.95) rotate(-12deg); opacity: 1; }
        100% { transform: translate(82vw, -72vh) scale(0.45) rotate(-5deg); opacity: 0; }
      }
      @media (prefers-reduced-motion: reduce) {
        .korlance-paper-plane-flyer { display: none !important; }
      }
    `;
    document.head.appendChild(style);
  }

  function getToastStack() {
    ensureStyles();
    let stack = document.getElementById('korlanceToastStack');
    if (!stack) {
      stack = document.createElement('div');
      stack.id = 'korlanceToastStack';
      stack.className = 'korlance-toast-stack';
      document.body.appendChild(stack);
    }
    return stack;
  }

  function showToast(title, message, level) {
    const stack = getToastStack();
    const tone = level === 'error' ? 'toast-error' : level === 'warning' ? 'toast-warning' : 'toast-success';
    const icon = level === 'error'
      ? '<i class="fa-solid fa-triangle-exclamation"></i>'
      : level === 'warning'
        ? '<i class="fa-solid fa-circle-info"></i>'
        : '<i class="fa-solid fa-paper-plane"></i>';

    const card = document.createElement('div');
    card.className = `korlance-toast-card ${tone}`;
    const iconBox = document.createElement('div');
    iconBox.className = 'korlance-toast-icon';
    iconBox.innerHTML = icon;

    const bodyBox = document.createElement('div');
    bodyBox.style.cssText = 'flex: 1 1 auto; min-width: 0;';
    const titleEl = document.createElement('div');
    titleEl.style.cssText = 'font-weight: 700; margin-bottom: 2px;';
    titleEl.textContent = String(title || '');
    const msgEl = document.createElement('div');
    msgEl.style.cssText = 'color: #CBD5E1; font-size: 0.8rem; word-break: break-word;';
    msgEl.textContent = String(message || '');
    bodyBox.appendChild(titleEl);
    bodyBox.appendChild(msgEl);

    const closeBtn = document.createElement('button');
    closeBtn.type = 'button';
    closeBtn.setAttribute('aria-label', 'Close');
    closeBtn.style.cssText = 'background:none;border:none;color:#94A3B8;font-size:1rem;cursor:pointer;line-height:1;';
    closeBtn.innerHTML = '&times;';
    closeBtn.addEventListener('click', () => card.remove());

    card.appendChild(iconBox);
    card.appendChild(bodyBox);
    card.appendChild(closeBtn);
    stack.appendChild(card);
    requestAnimationFrame(() => card.classList.add('show'));
    setTimeout(() => {
      card.classList.remove('show');
      setTimeout(() => card.remove(), 320);
    }, 5500);
  }

  function launchPaperPlane(originEl) {
    if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
      return;
    }
    ensureStyles();
    const rect = originEl ? originEl.getBoundingClientRect() : { left: window.innerWidth * 0.25, top: window.innerHeight * 0.72, width: 40, height: 40 };
    const flyer = document.createElement('div');
    flyer.className = 'korlance-paper-plane-flyer';
    flyer.style.left = Math.max(20, rect.left + rect.width / 2 - 28) + 'px';
    flyer.style.top = Math.min(window.innerHeight - 60, rect.top + rect.height / 2 - 28) + 'px';
    flyer.style.animation = 'korlancePlaneLaunch 1.05s cubic-bezier(0.22, 1, 0.36, 1) forwards';
    flyer.innerHTML = `
      <svg viewBox="0 0 64 64" fill="none" xmlns="http://www.w3.org/2000/svg">
        <defs>
          <linearGradient id="kPlaneGrad" x1="6" y1="54" x2="58" y2="8" gradientUnits="userSpaceOnUse">
            <stop stop-color="#A855F7"/>
            <stop offset="1" stop-color="#38BDF8"/>
          </linearGradient>
        </defs>
        <path d="M58 6L6 29L25 36L50 15L32 41L46 56L58 6Z" fill="url(#kPlaneGrad)"/>
        <path d="M25 36V53L34 42" fill="#7C3AED"/>
      </svg>
    `;
    document.body.appendChild(flyer);
    setTimeout(() => flyer.remove(), 1100);
  }

  window.KorlanceToast = showToast;
  window.KorlanceFlyPlane = launchPaperPlane;

  // Ultra-fast in-place DOM soft refresh after email/task completion (zero full-page browser reload)
  async function softRefreshAdminView() {
    const currentMain = document.querySelector('main.admin-content');
    if (!currentMain) return false;
    try {
      const resp = await fetch(window.location.href, {
        method: 'GET',
        headers: { 'X-Korlance-Soft-Refresh': '1' },
        credentials: 'same-origin',
        cache: 'no-store',
      });
      if (!resp.ok || (resp.url && resp.url.includes('/thuu/login/'))) return false;
      const htmlText = await resp.text();
      const doc = new DOMParser().parseFromString(htmlText, 'text/html');
      const freshMain = doc.querySelector('main.admin-content');
      if (!freshMain) return false;

      // Save scroll offsets cleanly before swap
      const winX = window.scrollX;
      const winY = window.scrollY;
      const tableScrolls = Array.from(currentMain.querySelectorAll('.table-responsive')).map(el => el.scrollLeft);

      // Remove previously hoisted body-level closed modals so fresh swapped modals never duplicate IDs
      document.querySelectorAll('body > [data-admin-portal-modal="1"]').forEach(el => {
        if (!el.classList.contains('show')) el.remove();
      });
      if (!document.querySelector('.modal.show')) {
        document.querySelectorAll('.modal-backdrop').forEach(el => el.remove());
        document.body.classList.remove('modal-open');
        document.body.style.overflow = '';
        document.body.style.paddingRight = '';
      }

      if (currentMain.querySelector('canvas')) {
        // Preserve Chart.js canvases on analytics pages: update only tables/badges inside cards cleanly
        const curBodies = currentMain.querySelectorAll('table tbody');
        const newBodies = freshMain.querySelectorAll('table tbody');
        if (curBodies.length === newBodies.length) {
          curBodies.forEach((tb, idx) => { tb.innerHTML = newBodies[idx].innerHTML; });
        }
      } else {
        // Swap entire main content cleanly in one frame (no flash, preserves sidebar/scripts)
        currentMain.innerHTML = freshMain.innerHTML;
      }

      Array.from(currentMain.querySelectorAll('.table-responsive')).forEach((el, idx) => {
        if (tableScrolls[idx] !== undefined) el.scrollLeft = tableScrolls[idx];
      });
      window.scrollTo(winX, winY);
      document.dispatchEvent(new CustomEvent('korlance:soft-refreshed'));
      return true;
    } catch (_) {
      return false;
    }
  }
  window.KorlanceSoftRefresh = softRefreshAdminView;

  // Intercept any form with data-async-mail="true"
  document.addEventListener('submit', async function (evt) {
    const form = evt.target;
    if (!form || form.dataset.asyncMail !== 'true') return;

    const submitter = evt.submitter || form.querySelector('button[type="submit"]');
    if (submitter && submitter.dataset.skipAsync === 'true') return;
    if (submitter && submitter.name === 'action' && (submitter.value || '').includes('download')) return;

    evt.preventDefault();

    // Respect optional confirmation prompt
    const confirmText = (submitter && submitter.dataset.confirm) || form.dataset.confirm || '';
    if (confirmText && !window.confirm(confirmText)) return;

    const formData = new FormData(form);
    if (submitter && submitter.name) {
      formData.set(submitter.name, submitter.value);
    }

    const origHtml = submitter ? submitter.innerHTML : '';
    if (submitter) {
      submitter.disabled = true;
      submitter.innerHTML = '<span class="spinner-border spinner-border-sm me-1" role="status" aria-hidden="true"></span> Sending...';
    }

    try {
      const actionUrl = form.getAttribute('action') || window.location.href;
      const resp = await fetch(actionUrl, {
        method: (form.getAttribute('method') || 'POST').toUpperCase(),
        headers: {
          'X-Requested-With': 'XMLHttpRequest',
          'Accept': 'application/json',
        },
        body: formData,
        credentials: 'same-origin',
      });

      const contentType = resp.headers.get('content-type') || '';
      let data = null;
      if (contentType.includes('application/json')) {
        data = await resp.json();
      } else {
        throw new Error('Unexpected response format while dispatching email.');
      }

      if (resp.ok && data && data.ok) {
        launchPaperPlane(submitter || form);
        showToast(data.title || 'Email Dispatched', data.message || 'Mail sent successfully without reload.', 'success');
        if (typeof form.onAsyncMailSuccess === 'function') {
          form.onAsyncMailSuccess(data, submitter);
        }
        document.dispatchEvent(new CustomEvent('korlance:mail-sent', { detail: { form, submitter, data } }));
        await softRefreshAdminView();
      } else {
        showToast((data && data.title) || 'Dispatch Notice', (data && data.message) || 'Could not dispatch email.', data && data.level ? data.level : 'error');
        if (resp.status === 401 && data && data.redirect) {
          setTimeout(() => { window.location.href = data.redirect; }, 1200);
        } else if (data && (data.fail_count || data.sent_count)) {
          await softRefreshAdminView();
        }
      }
    } catch (err) {
      showToast('Mail Dispatch Error', err && err.message ? err.message : 'Network error sending email.', 'error');
    } finally {
      if (submitter && document.body.contains(submitter)) {
        submitter.disabled = false;
        submitter.innerHTML = origHtml;
      }
    }
  });
})();
