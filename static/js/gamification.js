/* PythonQuest Global Gamification Effects (XP Counters, Toasts, Level-Up, Confetti) */

function getCookie(name) {
  const value = `; ${document.cookie}`;
  const parts = value.split(`; ${name}=`);
  if (parts.length === 2) return parts.pop().split(';').shift();
  return '';
}

window.PQ = {
  csrfToken: () => getCookie('csrftoken'),

  fireConfetti(intensity = 'normal') {
    if (typeof confetti !== 'function') return;
    if (intensity === 'big') {
      confetti({ particleCount: 110, spread: 80, origin: { y: 0.6 } });
      setTimeout(() => confetti({ particleCount: 70, angle: 60, spread: 60, origin: { x: 0 } }), 200);
      setTimeout(() => confetti({ particleCount: 70, angle: 120, spread: 60, origin: { x: 1 } }), 350);
    } else {
      confetti({ particleCount: 55, spread: 60, origin: { y: 0.7 } });
    }
  },

  showToast(title, subtitle = '', icon = '✨', type = 'success') {
    const container = document.getElementById('pq-toast-container');
    if (!container) return;
    const colors = {
      success: 'border-emerald-200 bg-white text-slate-900',
      xp: 'border-indigo-200 bg-indigo-50 text-indigo-950',
      badge: 'border-amber-300 bg-amber-50 text-amber-950',
      info: 'border-slate-200 bg-white text-slate-900',
    };
    const toast = document.createElement('div');
    toast.className = `pq-animate-in flex items-center gap-3 px-4 py-3 rounded-2xl border shadow-lg max-w-sm ${colors[type] || colors.info}`;
    toast.innerHTML = `
      <span class="text-2xl leading-none">${icon}</span>
      <div class="min-w-0">
        <p class="font-bold text-sm leading-tight">${title}</p>
        ${subtitle ? `<p class="text-xs opacity-80 mt-0.5">${subtitle}</p>` : ''}
      </div>
    `;
    container.appendChild(toast);
    setTimeout(() => {
      toast.style.opacity = '0';
      toast.style.transform = 'translateX(20px)';
      toast.style.transition = 'all 0.3s ease';
      setTimeout(() => toast.remove(), 320);
    }, 4200);
  },

  handleRewards(data) {
    if (!data) return;
    if (data.xp_awarded && data.xp_awarded > 0) {
      this.showToast(`+${data.xp_awarded} XP Earned!`, 'Keep the momentum going!', '⚡', 'xp');
      const hudXp = document.getElementById('hud-xp-value');
      if (hudXp) {
        const current = parseInt(hudXp.textContent.replace(/,/g, ''), 10) || 0;
        this.animateNumber(hudXp, current, current + data.xp_awarded, 700);
      }
    }
    if (Array.isArray(data.new_badges) && data.new_badges.length > 0) {
      data.new_badges.forEach((b) => {
        this.showToast(`Badge Unlocked: ${b.name}`, b.description, b.icon || '🏆', 'badge');
      });
      this.fireConfetti('normal');
    }
    if (data.level_up) {
      this.showLevelUpModal(data.level_up);
    }
  },

  showLevelUpModal(lvl) {
    const modal = document.getElementById('pq-levelup-modal');
    if (!modal) return;
    document.getElementById('levelup-icon').textContent = lvl.badge_icon || '🚀';
    document.getElementById('levelup-title').textContent = `Level ${lvl.new_level}: ${lvl.level_name}`;
    modal.classList.remove('hidden');
    this.fireConfetti('big');
  },

  animateNumber(el, start, end, duration = 800) {
    const startTime = performance.now();
    const step = (now) => {
      const progress = Math.min((now - startTime) / duration, 1);
      const val = Math.floor(start + (end - start) * progress);
      el.textContent = val.toLocaleString();
      if (progress < 1) requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  }
};

document.addEventListener('DOMContentLoaded', () => {
  document.querySelectorAll('[data-count-up]').forEach((el) => {
    const target = parseInt(el.dataset.countUp, 10) || 0;
    if (target > 0) window.PQ.animateNumber(el, 0, target, 850);
  });
});
