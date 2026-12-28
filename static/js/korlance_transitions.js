/* BLUE ORIGIN Smooth GPU-Composited Navigation & Portal-Zoom Transitions:
 * - Public pages (Laptop + iPhone): Silky 60fps Apple iOS frosted depth + Portal Zoom transitions + Shared-Element Card Morph.
 * - Admin pages: Zero opacity flicker, zero transforms, instant zero-shutter navigation.
 */
(function () {
  if (window.__korlanceTransitionsInit) return;
  window.__korlanceTransitionsInit = true;

  const isAdmin = window.location.pathname.startsWith('/thuu');
  const durationMs = 340;
  let safetyTimer = null;

  function clearTransitionState() {
    document.body.classList.remove('k-ios-leaving');
    const overlay = document.getElementById('korlanceTransitionOverlay');
    if (overlay) overlay.classList.remove('is-active');
    document.querySelectorAll('.korlance-shared-ghost').forEach(el => el.remove());
    if (safetyTimer) {
      clearTimeout(safetyTimer);
      safetyTimer = null;
    }
  }

  function ensureTransitionDom() {
    if (isAdmin) return;
    if (document.getElementById('korlanceTransitionOverlay')) return;
    const style = document.createElement('style');
    style.id = 'korlanceTransitionStyles';
    style.textContent = `
      body {
        transition: opacity ${durationMs}ms cubic-bezier(0.22, 1, 0.36, 1);
      }
      body.k-ios-leaving {
        opacity: 0.78;
      }
      .korlance-tunnel-overlay {
        position: fixed;
        inset: 0;
        z-index: 10985;
        pointer-events: none;
        will-change: opacity, transform;
        background: radial-gradient(circle at center, rgba(24, 176, 248, 0.32) 0%, rgba(0, 112, 248, 0.68) 44%, rgba(0, 22, 80, 0.94) 100%);
        opacity: 0;
        transform: translateZ(0) scale(1.06);
        transition: opacity ${durationMs}ms cubic-bezier(0.22, 1, 0.36, 1), transform ${durationMs}ms cubic-bezier(0.22, 1, 0.36, 1);
        display: flex;
        align-items: center;
        justify-content: center;
      }
      .korlance-tunnel-overlay.is-active {
        pointer-events: auto;
        opacity: 1;
        transform: translateZ(0) scale(1);
      }
      .korlance-tunnel-ring {
        width: 104px;
        height: 104px;
        border-radius: 50%;
        border: 2px solid rgba(24, 176, 248, 0.85);
        box-shadow: 0 0 60px rgba(24, 176, 248, 0.75), inset 0 0 30px rgba(0, 112, 248, 0.65);
        transform: scale(0.65);
        transition: transform ${durationMs}ms cubic-bezier(0.22, 1, 0.36, 1);
        display: flex;
        align-items: center;
        justify-content: center;
      }
      .korlance-tunnel-overlay.is-active .korlance-tunnel-ring {
        transform: scale(1.32);
      }
      .korlance-shared-ghost {
        position: fixed;
        z-index: 10990;
        pointer-events: none;
        will-change: left, top, width, height, opacity;
        border-radius: 26px;
        background: linear-gradient(135deg, rgba(0, 32, 128, 0.94), rgba(0, 112, 248, 0.94) 55%, rgba(24, 176, 248, 0.92));
        border: 1px solid rgba(220, 231, 245, 0.6);
        box-shadow: 0 24px 68px rgba(0, 32, 128, 0.55);
        transition: all 0.36s cubic-bezier(0.22, 1, 0.36, 1);
      }
      @keyframes korlanceIosEnter {
        from { opacity: 0; transform: translate3d(0, 12px, 0); }
        to { opacity: 1; transform: translate3d(0, 0, 0); }
      }
      .korlance-ios-enter {
        animation: korlanceIosEnter 0.4s cubic-bezier(0.22, 1, 0.36, 1) both;
      }
    `;
    document.head.appendChild(style);

    const overlay = document.createElement('div');
    overlay.id = 'korlanceTransitionOverlay';
    overlay.className = 'korlance-tunnel-overlay';
    overlay.innerHTML = `
      <div class="korlance-tunnel-ring">
        <svg viewBox="0 0 64 64" width="38" height="38" fill="none">
          <path d="M58 6L6 29L25 36L50 15L32 41L46 56L58 6Z" fill="#FFFFFF"/>
          <path d="M25 36V53L34 42" fill="#18B0F8"/>
        </svg>
      </div>
    `;
    document.body.appendChild(overlay);
  }

  if (isAdmin) return;

  function onDomReady() {
    clearTransitionState();
    ensureTransitionDom();
    document.querySelectorAll('main, section:first-of-type').forEach(el => el.classList.add('korlance-ios-enter'));
  }

  if (document.readyState === 'loading') {
    window.addEventListener('DOMContentLoaded', onDomReady);
  } else {
    onDomReady();
  }

  document.addEventListener('click', function (evt) {
    if (evt.defaultPrevented) return;
    const link = evt.target.closest('a[href]');
    if (!link) return;
    if (link.target === '_blank' || link.hasAttribute('download')) return;
    if (link.hasAttribute('data-bs-toggle') || link.hasAttribute('data-no-transition')) return;
    if (evt.ctrlKey || evt.metaKey || evt.shiftKey || evt.altKey) return;

    const href = link.getAttribute('href') || '';
    if (!href || href.startsWith('#') || href.startsWith('mailto:') || href.startsWith('tel:') || href.startsWith('javascript:')) return;
    if (href.includes('export') || href.includes('logout') || href.includes('format=pdf')) return;

    let url;
    try {
      url = new URL(href, window.location.origin);
    } catch (_) {
      return;
    }
    if (url.origin !== window.location.origin) return;
    if (url.pathname === window.location.pathname && url.search === window.location.search) return;

    evt.preventDefault();
    ensureTransitionDom();

    if (link.hasAttribute('data-shared-course')) {
      const rect = link.getBoundingClientRect();
      const ghost = document.createElement('div');
      ghost.className = 'korlance-shared-ghost';
      ghost.style.left = rect.left + 'px';
      ghost.style.top = rect.top + 'px';
      ghost.style.width = rect.width + 'px';
      ghost.style.height = rect.height + 'px';
      ghost.style.opacity = '0.94';
      document.body.appendChild(ghost);
      requestAnimationFrame(() => {
        ghost.style.left = '0px';
        ghost.style.top = '0px';
        ghost.style.width = '100vw';
        ghost.style.height = '100vh';
        ghost.style.borderRadius = '0px';
        ghost.style.opacity = '1';
      });
      safetyTimer = setTimeout(clearTransitionState, 1500);
      setTimeout(() => { window.location.href = url.href; }, 90);
      return;
    }

    document.body.classList.add('k-ios-leaving');
    const overlay = document.getElementById('korlanceTransitionOverlay');
    if (overlay) {
      requestAnimationFrame(() => overlay.classList.add('is-active'));
      safetyTimer = setTimeout(clearTransitionState, 1500);
      setTimeout(() => { window.location.href = url.href; }, 75);
    } else {
      window.location.href = url.href;
    }
  });

  window.addEventListener('pageshow', clearTransitionState);
  document.addEventListener('visibilitychange', function () {
    if (document.visibilityState === 'visible') clearTransitionState();
  });
})();
