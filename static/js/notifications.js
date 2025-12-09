// Source / AI Citation
// Description: Toast notification helper (showNotification) for Django/Tailwind project.
// AI Use: Generated with GitHub Copilot (GPT-4.1) on 2025-10-23.
// Prompt Summary: Help with my implementation of a JS function to show a toast notification.
// Notes: Modified for auto-dismiss, close button, and Tailwind styling

// Usage: showNotification('Hello', 'message'|'success'|'sale', 3000)
(function () {
  function createNotification(message, type, duration) {
    var container = document.getElementById('global-notification');
    if (!container) return null;

    var notif = document.createElement('div');
    notif.className = 'max-w-sm w-full bg-white border border-gray-200 shadow-lg rounded-md p-3 mb-2 pointer-events-auto transform transition-all duration-300 opacity-0 translate-y-2';

    if (type === 'message') notif.className += ' border-blue-200';
    if (type === 'success') notif.className += ' border-green-200';
    if (type === 'sale') notif.className += ' border-red-200';

    
    var displayMessage = String(message || '');

    notif.innerHTML = '<div class="flex items-start gap-3">'
      + '<div class="flex-1 text-sm text-gray-800" style="max-width:30ch; display:-webkit-box; -webkit-line-clamp:3; -webkit-box-orient:vertical; overflow:hidden; text-overflow:ellipsis; word-break:break-word;">' + displayMessage + '</div>'
      + '<button class="close-btn text-gray-500 hover:text-gray-700 ml-2">&times;</button>'
      + '</div>';

    container.appendChild(notif);

    requestAnimationFrame(function () {
      notif.classList.remove('opacity-0');
      notif.classList.add('opacity-100');
      notif.classList.remove('translate-y-2');
      notif.classList.add('translate-y-0');
    });

    function hide() {
      notif.classList.add('opacity-0');
      notif.classList.add('translate-y-2');
      window.setTimeout(function () {
        try { notif.remove(); } catch (e) { if (notif.parentNode) notif.parentNode.removeChild(notif); }
      }, 300);
    }

    var btn = notif.querySelector('.close-btn');
    if (btn) btn.addEventListener('click', hide);

    if (typeof duration === 'number' && duration > 0) {
      setTimeout(hide, duration);
    }

    return notif;
  }

  window.showNotification = function (message, type, duration) {
    // defaults: type 'message', duration 3000ms
    if (typeof type === 'number') { duration = type; type = 'info'; }
    type = type || 'message';
    duration = typeof duration === 'number' ? duration : 3000;
    return createNotification(String(message), type, duration);
  };
})();