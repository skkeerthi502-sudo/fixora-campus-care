/* Fixora – small UI helpers */
(function () {
  'use strict';
  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* Scroll reveal */
  var items = document.querySelectorAll('.reveal');
  if ('IntersectionObserver' in window && !reduce) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); } });
    }, { threshold: 0.12 });
    items.forEach(function (el, i) { el.style.transitionDelay = (i % 4) * 60 + 'ms'; io.observe(el); });
  } else { items.forEach(function (el) { el.classList.add('in'); }); }

  /* Count-up numbers */
  document.querySelectorAll('[data-count]').forEach(function (el) {
    var target = parseInt(el.dataset.count, 10) || 0;
    if (reduce || target === 0) { el.textContent = target; return; }
    var start = null;
    function tick(ts) {
      if (!start) start = ts;
      var p = Math.min((ts - start) / 900, 1);
      el.textContent = Math.round(target * (1 - Math.pow(1 - p, 3)));
      if (p < 1) requestAnimationFrame(tick);
    }
    requestAnimationFrame(tick);
  });

  /* Mobile sidebar */
  var sidebar = document.getElementById('sidebar'), scrim = document.getElementById('scrim'), menuBtn = document.getElementById('menuBtn');
  function toggleMenu(open) {
    if (!sidebar) return;
    sidebar.classList.toggle('open', open);
    scrim.classList.toggle('show', open);
  }
  if (menuBtn) menuBtn.addEventListener('click', function () { toggleMenu(!sidebar.classList.contains('open')); });
  if (scrim) scrim.addEventListener('click', function () { toggleMenu(false); });

  /* Password show/hide */
  document.querySelectorAll('[data-toggle-password]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      var input = document.getElementById(btn.dataset.togglePassword);
      var show = input.type === 'password';
      input.type = show ? 'text' : 'password';
      btn.innerHTML = '<i class="bi ' + (show ? 'bi-eye-slash' : 'bi-eye') + '"></i>';
    });
  });

  /* Login role switch: update heading + register hint */
  var roleInputs = document.querySelectorAll('.role-switch input');
  var title = document.getElementById('loginTitle'), hint = document.getElementById('registerHint');
  roleInputs.forEach(function (r) {
    r.addEventListener('change', function () {
      title.textContent = r.value.charAt(0).toUpperCase() + r.value.slice(1) + ' login';
      if (hint) hint.hidden = r.value !== 'student';
    });
  });

  /* Confirm destructive forms */
  document.querySelectorAll('form[data-confirm]').forEach(function (f) {
    f.addEventListener('submit', function (e) { if (!window.confirm(f.dataset.confirm)) e.preventDefault(); });
  });

  /* Image preview + drag highlight */
  var imgInput = document.getElementById('imageInput'), preview = document.getElementById('imagePreview'), zone = document.getElementById('dropZone');
  if (imgInput) {
    imgInput.addEventListener('change', function () {
      var file = imgInput.files[0];
      if (!file) return;
      if (file.size > 5 * 1024 * 1024) { alert('Please choose an image under 5 MB.'); imgInput.value = ''; return; }
      preview.src = URL.createObjectURL(file);
      preview.hidden = false;
      zone.querySelector('.drop-empty').hidden = true;
    });
    ['dragenter', 'dragover'].forEach(function (ev) { zone.addEventListener(ev, function () { zone.classList.add('drag'); }); });
    ['dragleave', 'drop'].forEach(function (ev) { zone.addEventListener(ev, function () { zone.classList.remove('drag'); }); });
  }

  /* Auto-dismiss flash messages */
  document.querySelectorAll('.flash-alert').forEach(function (a) {
    setTimeout(function () { if (window.bootstrap) bootstrap.Alert.getOrCreateInstance(a).close(); }, 5500);
  });

  /* Home hero: live complaint demo cycling through the real status flow */
  var demo = document.getElementById('heroDemo');
  if (demo) {
    var tracker = demo.querySelector('.tracker'), lis = demo.querySelectorAll('.tracker li');
    var pill = document.getElementById('demoPill'), note = document.getElementById('demoNote');
    var flow = [
      ['Submitted', 'Your complaint is in. The admin will review it shortly.'],
      ['Under Review', 'The admin is checking the details and your photo.'],
      ['Assigned', 'An electrician from the maintenance team has the job.'],
      ['In Progress', 'The technician is on site fixing it right now.'],
      ['Resolved', 'Fixed! The staff added resolution remarks.']
    ];
    var i = 0;
    var render = function () {
      tracker.style.setProperty('--cur', i);
      lis.forEach(function (li, k) {
        li.classList.toggle('done', k < i || i === 4);
        li.classList.toggle('current', k === i && i !== 4);
      });
      pill.textContent = flow[i][0];
      pill.className = 'status-pill st-' + flow[i][0].toLowerCase().replace(' ', '-');
      note.textContent = flow[i][1];
    };
    render();
    if (!reduce) setInterval(function () { i = (i + 1) % flow.length; render(); }, 2600);
  }
})();
