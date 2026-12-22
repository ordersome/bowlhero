// 碗碗俠官網的互動：進場動態、大圖輪播、菜單分類切換。
(function () {
  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  // 進場：區塊快進到畫面時浮上來
  var rises = document.querySelectorAll('[data-rise]');
  if ('IntersectionObserver' in window && !reduce) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        // 已經在畫面上方的也一起出現，跳錨點、拉捲軸時不會留空白
        if (e.isIntersecting || e.boundingClientRect.top < 0) { e.target.classList.add('in'); io.unobserve(e.target); }
      });
    }, { rootMargin: '0px 0px 12% 0px', threshold: 0 });
    rises.forEach(function (el) { io.observe(el); });
  } else {
    rises.forEach(function (el) { el.classList.add('in'); });
  }

  // 大圖輪播：手指可以滑，點點可以按；每 5 秒自動換，碰過就不再自動換
  var track = document.querySelector('.track');
  if (track) {
    var dots = Array.prototype.slice.call(document.querySelectorAll('.dots button'));
    var now = 0, timer = null, touched = false, auto = false;
    var go = function (n) { track.scrollTo({ left: n * track.clientWidth, behavior: reduce ? 'auto' : 'smooth' }); };
    var stop = function () { clearInterval(timer); timer = null; };
    var start = function () { if (!timer && !touched && !reduce) timer = setInterval(function () { auto = true; go((now + 1) % dots.length); }, 5000); };
    var hold = function () { touched = true; stop(); };
    track.addEventListener('scroll', function () {
      var n = Math.round(track.scrollLeft / track.clientWidth);
      if (n === now || !dots[n]) return;
      dots[now].removeAttribute('aria-current'); dots[n].setAttribute('aria-current', 'true'); now = n;
      if (!auto) hold(); // 不是自動換的，就是客人自己滑的
      auto = false;
    }, { passive: true });
    dots.forEach(function (d, n) { d.addEventListener('click', function () { hold(); go(n); }); });
    var hero = track.parentNode;
    hero.addEventListener('mouseenter', stop); hero.addEventListener('mouseleave', start);
    hero.addEventListener('focusin', stop); hero.addEventListener('focusout', start);
    window.addEventListener('resize', function () { track.scrollTo({ left: now * track.clientWidth, behavior: 'auto' }); });
    document.addEventListener('visibilitychange', function () { document.hidden ? stop() : start(); });
    start();
  }

  // 菜單：按鈕切換分類，一次只看一類
  var tablist = document.querySelector('[role="tablist"]');
  if (tablist) {
    var tabs = Array.prototype.slice.call(tablist.querySelectorAll('[role="tab"]'));
    var select = function (tab, focus) {
      tabs.forEach(function (t) {
        var on = t === tab;
        t.setAttribute('aria-selected', on ? 'true' : 'false');
        t.tabIndex = on ? 0 : -1;
        document.getElementById(t.getAttribute('aria-controls')).classList.toggle('on', on);
      });
      if (focus) tab.focus();
    };
    tabs.forEach(function (t, n) {
      t.addEventListener('click', function () { select(t); });
      t.addEventListener('keydown', function (ev) {
        var d = ev.key === 'ArrowRight' ? 1 : ev.key === 'ArrowLeft' ? -1 : 0;
        if (d) { ev.preventDefault(); select(tabs[(n + d + tabs.length) % tabs.length], true); }
      });
    });
  }
})();
