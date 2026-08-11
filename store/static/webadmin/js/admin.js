/* Kamba Admin — progressive enhancement only. No framework. */
(function () {
  "use strict";

  /* ---------- sidebar toggle ---------- */
  document.querySelectorAll("[data-sidebar-toggle]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var sb = document.getElementById("wa-sidebar");
      if (sb) sb.classList.toggle("open");
    });
  });

  /* ---------- toasts (from Django messages) ---------- */
  function pushToast(kind, text) {
    var stack = document.querySelector(".wa-toast-stack");
    if (!stack) {
      stack = document.createElement("div");
      stack.className = "wa-toast-stack";
      document.body.appendChild(stack);
    }
    var t = document.createElement("div");
    t.className = "wa-toast " + kind;
    t.setAttribute("role", "status");
    t.textContent = text;
    stack.appendChild(t);
    setTimeout(function () {
      t.style.opacity = "0";
      t.style.transition = "opacity .3s";
      setTimeout(function () { t.remove(); }, 300);
    }, 4000);
  }
  document.querySelectorAll("[data-wa-messages]").forEach(function (el) {
    var raw = el.getAttribute("data-wa-messages");
    if (!raw) return;
    try {
      JSON.parse(raw).forEach(function (m) { pushToast(m.kind, m.text); });
    } catch (e) { /* ignore malformed payload */ }
    el.remove();
  });

  /* ---------- confirm dialog (never alert()) ---------- */
  var confirmModal = document.getElementById("wa-confirm-modal");
  var confirmForm = document.getElementById("wa-confirm-form");
  var confirmTitle = document.getElementById("wa-confirm-title");
  var confirmText = document.getElementById("wa-confirm-text");
  var confirmBtn = document.getElementById("wa-confirm-submit");
  var confirmClose = document.getElementById("wa-confirm-close");

  document.addEventListener("click", function (e) {
    var t = e.target.closest("[data-confirm]");
    if (!t || !confirmModal) return;
    e.preventDefault();
    confirmForm.action = t.getAttribute("href") || t.getAttribute("data-action") || "";
    confirmForm.method = t.getAttribute("data-method") || "post";
    confirmTitle.textContent = t.getAttribute("data-confirm-title") || "Are you sure?";
    confirmText.textContent = t.getAttribute("data-confirm-text") || "This action cannot be undone.";
    confirmBtn.textContent = t.getAttribute("data-confirm-button") || "Confirm";
    confirmModal.classList.add("open");
  });

  function closeConfirm() {
    if (confirmModal) confirmModal.classList.remove("open");
  }
  if (confirmClose) confirmClose.addEventListener("click", closeConfirm);
  var confirmCancel = document.getElementById("wa-confirm-cancel");
  if (confirmCancel) confirmCancel.addEventListener("click", closeConfirm);
  if (confirmModal) confirmModal.addEventListener("click", function (e) {
    if (e.target === confirmModal) closeConfirm();
  });
  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape") closeConfirm();
  });

  /* ---------- disable submit buttons to prevent double-submit ---------- */
  document.addEventListener("submit", function (e) {
    var form = e.target;
    if (!form.classList.contains("wa-form")) return;
    var btn = form.querySelector("button[type=submit]");
    if (btn) {
      btn.disabled = true;
      btn.dataset.orig = btn.innerHTML;
      btn.innerHTML = btn.getAttribute("data-loading") || "Saving…";
    }
  });

  /* ---------- tabs ---------- */
  document.querySelectorAll("[data-wa-tabs]").forEach(function (wrap) {
    wrap.querySelectorAll(".wa-tab").forEach(function (tab) {
      tab.addEventListener("click", function () {
        wrap.querySelectorAll(".wa-tab").forEach(function (x) { x.classList.remove("active"); });
        tab.classList.add("active");
        var target = tab.getAttribute("data-tab");
        document.querySelectorAll("[data-wa-pane]").forEach(function (p) {
          p.classList.toggle("active", p.getAttribute("data-wa-pane") === target);
        });
      });
    });
  });

  /* ---------- table select-all ---------- */
  document.querySelectorAll("[data-wa-table]").forEach(function (table) {
    var all = table.querySelector(".wa-check-all");
    if (!all) return;
    all.addEventListener("change", function () {
      table.querySelectorAll(".wa-row-check").forEach(function (c) {
        c.checked = all.checked;
        c.disabled = !all.checked;
      });
    });
  });

  /* ---------- image preview ---------- */
  document.querySelectorAll("[data-image-preview]").forEach(function (input) {
    input.addEventListener("change", function () {
      var target = document.getElementById(input.getAttribute("data-image-preview"));
      if (!target || !input.files || !input.files[0]) return;
      var url = URL.createObjectURL(input.files[0]);
      target.src = url;
      target.style.display = "block";
    });
  });

  /* ---------- global search (debounced) ---------- */
  var searchInput = document.getElementById("wa-global-search");
  var searchBox = document.getElementById("wa-global-search-results");
  var searchTimer = null;

  function hideSearch() { if (searchBox) searchBox.classList.remove("open"); }
  if (searchInput && searchBox) {
    searchInput.addEventListener("input", function () {
      clearTimeout(searchTimer);
      var q = searchInput.value.trim();
      if (q.length < 2) { hideSearch(); return; }
      searchTimer = setTimeout(function () {
        fetch(searchInput.getAttribute("data-url") + "?q=" + encodeURIComponent(q))
          .then(function (r) { return r.json(); })
          .then(function (data) { renderSearch(data, q); })
          .catch(function () { hideSearch(); });
      }, 250);
    });
    document.addEventListener("click", function (e) {
      if (!e.target.closest(".wa-search")) hideSearch();
    });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape") hideSearch();
    });
  }

  function renderSearch(data, q) {
    if (!searchBox) return;
    var html = "";
    if (data.products && data.products.length) {
      html += '<div class="wa-search-group">Products</div>';
      data.products.forEach(function (p) {
        html += '<a class="wa-search-row" href="' + p.url + '"><i class="fa fa-box-open"></i> ' + p.name + '<span class="sub">' + p.price + '</span></a>';
      });
    }
    if (data.customers && data.customers.length) {
      html += '<div class="wa-search-group">Customers</div>';
      data.customers.forEach(function (c) {
        html += '<a class="wa-search-row" href="' + c.url + '"><i class="fa fa-user"></i> ' + c.name + '<span class="sub">' + c.email + '</span></a>';
      });
    }
    if (data.orders && data.orders.length) {
      html += '<div class="wa-search-group">Orders</div>';
      data.orders.forEach(function (o) {
        html += '<a class="wa-search-row" href="' + o.url + '"><i class="fa fa-cart-shopping"></i> ' + o.ref + '<span class="sub">' + o.total + '</span></a>';
      });
    }
    if (!html) {
      html = '<div class="wa-search-empty">No results for &ldquo;' + q + '&rdquo;</div>';
    }
    searchBox.innerHTML = html;
    searchBox.classList.add("open");
  }
})();
