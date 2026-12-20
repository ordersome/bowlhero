// 碗碗俠官網的互動：進場動態、勾菜排一桌。
(function () {
  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  // 進場：每個區塊進到畫面時，裡面的東西依序浮上來
  var rises = document.querySelectorAll('[data-rise]');
  if ('IntersectionObserver' in window && !reduce) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); }
      });
    }, { rootMargin: '0px 0px 12% 0px', threshold: 0 });
    rises.forEach(function (el) { io.observe(el); });
    // 一下子捲很遠（點錨點、拉捲軸）時，跳過的區塊也一起出現，不留空白
    var pending = false;
    var sweep = function () {
      pending = false;
      rises.forEach(function (el) {
        if (!el.classList.contains('in') && el.getBoundingClientRect().top < window.innerHeight * 1.12) {
          el.classList.add('in'); io.unobserve(el);
        }
      });
    };
    window.addEventListener('scroll', function () { if (!pending) { pending = true; requestAnimationFrame(sweep); } }, { passive: true });
    sweep();
  } else {
    rises.forEach(function (el) { el.classList.add('in'); });
  }

  // 首屏照片：慢慢換下一碗，分頁看不到時暫停
  var fade = document.querySelector('[data-fade]');
  if (fade && !reduce) {
    var imgs = fade.querySelectorAll('img');
    var i = 0, timer = null;
    var step = function () {
      imgs[i].classList.remove('on');
      i = (i + 1) % imgs.length;
      imgs[i].classList.add('on');
    };
    var start = function () { if (!timer) timer = setInterval(step, 5600); };
    var stop = function () { clearInterval(timer); timer = null; };
    imgs.forEach(function (im) { im.loading = 'eager'; });
    start();
    document.addEventListener('visibilitychange', function () { document.hidden ? stop() : start(); });
  }

  // 吃法分頁：現炒／小碗菜／外帶
  var tablist = document.querySelector('[role="tablist"]');
  if (tablist) {
    var tabs = Array.prototype.slice.call(tablist.querySelectorAll('[role="tab"]'));
    var plates = document.querySelectorAll('.plate img');
    var select = function (tab, focus) {
      tabs.forEach(function (t) {
        var on = t === tab;
        t.setAttribute('aria-selected', on ? 'true' : 'false');
        t.tabIndex = on ? 0 : -1;
        document.getElementById(t.getAttribute('aria-controls')).hidden = !on;
      });
      var key = tab.id.replace('tab-', '');
      plates.forEach(function (p) { p.classList.toggle('on', p.dataset.pane === key); });
      if (focus) tab.focus();
    };
    tabs.forEach(function (t, n) {
      t.addEventListener('click', function () { select(t); });
      t.addEventListener('keydown', function (ev) {
        if (ev.key === 'ArrowRight') { ev.preventDefault(); select(tabs[(n + 1) % tabs.length], true); }
        if (ev.key === 'ArrowLeft') { ev.preventDefault(); select(tabs[(n - 1 + tabs.length) % tabs.length], true); }
      });
    });
  }

  // 勾菜排一桌：勾幾道，下面算出這一桌有幾碗
  document.querySelectorAll('.sheet').forEach(function (sheet) {
    var picks = sheet.querySelectorAll('.pick');
    var box = sheet.querySelector('.tally');
    if (!picks.length || !box) return;
    box.hidden = false;
    var count = box.querySelector('.tally-count');
    var list = box.querySelector('.tally-list');
    var update = function () {
      var fresh = [], bowl = [];
      picks.forEach(function (p) { if (p.checked) (p.dataset.kind === '現炒' ? fresh : bowl).push(p.dataset.name); });
      if (!fresh.length && !bowl.length) {
        count.textContent = '還沒勾';
        list.textContent = '點菜照片上的＋，這裡會排出你的一桌。';
        return;
      }
      var parts = [];
      if (fresh.length) parts.push('現炒主菜 ' + fresh.length + ' 道');
      if (bowl.length) parts.push('功夫小碗菜 ' + bowl.length + ' 碗');
      count.textContent = parts.join('、') + '，白飯吃到飽';
      list.textContent = fresh.concat(bowl).join('・');
    };
    picks.forEach(function (p) { p.addEventListener('change', update); });
    box.querySelector('.tally-clear').addEventListener('click', function () {
      picks.forEach(function (p) { p.checked = false; });
      update();
    });
    update();
  });

})();
