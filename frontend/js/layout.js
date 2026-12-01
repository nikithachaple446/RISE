(function (global) {
  function isActive(href) {
    const file = global.location.pathname.split("/").pop() || "index.html";
    return file === href;
  }

  function navLink(href, label) {
    const current = isActive(href) ? ' aria-current="page" class="is-active"' : "";
    return '<a href="' + href + '"' + current + ">" + label + "</a>";
  }

  function renderHeader(user) {
    const loggedIn = Boolean(user);
    const publicNav =
      navLink("index.html", "Home") +
      '<a href="index.html#levels">Levels</a>' +
      '<a href="index.html#features">Features</a>' +
      '<a href="index.html#how-rise-works">How RISE works</a>';
    const appNav =
      navLink("dashboard.html", "Dashboard") +
      navLink("guidance.html", "Guidance") +
      navLink("research.html", "Research") +
      navLink("identify.html", "Identify") +
      navLink("skill.html", "Skill") +
      navLink("evolve.html", "Evolve");
    const actions = loggedIn
      ? navLink("profile.html", "Profile") +
        '<button class="button button-ghost" type="button" id="logout-btn">Logout</button>'
      : '<a class="button button-ghost" href="login.html">Login</a>' +
        '<a class="button button-primary" href="register.html">Register</a>';

    return (
      '<header class="site-header">' +
      '<div class="header-inner">' +
      '<a class="logo" href="index.html">RISE</a>' +
      '<button class="nav-toggle-label" type="button" id="nav-toggle" aria-expanded="false" aria-controls="site-nav"><span></span><span class="visually-hidden">Toggle navigation</span></button>' +
      '<nav class="site-nav" id="site-nav" aria-label="Main">' +
      (loggedIn ? appNav : publicNav) +
      "</nav>" +
      '<div class="header-actions">' +
      actions +
      "</div></div></header>"
    );
  }

  function renderFooter() {
    return (
      '<footer class="site-footer">' +
      '<div class="footer-inner">' +
      "<div>" +
      '<p class="logo">RISE</p>' +
      '<p class="tagline">Research • Identify • Skill • Evolve</p>' +
      "<p>Helping students explore education and career possibilities.</p>" +
      '<p class="footer-contact">Contact: <a href="mailto:guidance@rise-students.local">guidance@rise-students.local</a></p>' +
      "</div>" +
      '<nav aria-label="Footer">' +
      '<a href="index.html">Home</a>' +
      '<a href="dashboard.html">Dashboard</a>' +
      '<a href="research.html">Research</a>' +
      '<a href="identify.html">Identify</a>' +
      '<a href="skill.html">Skill</a>' +
      '<a href="evolve.html">Evolve</a>' +
      "</nav></div></footer>"
    );
  }

  function mount(user) {
    const headerHost = document.getElementById("site-header");
    const footerHost = document.getElementById("site-footer");
    if (headerHost) headerHost.innerHTML = renderHeader(user);
    if (footerHost) footerHost.innerHTML = renderFooter();
    const logout = document.getElementById("logout-btn");
    if (logout) {
      logout.addEventListener("click", function () {
        global.RISE.auth.logout();
      });
    }
    const navToggle = document.getElementById("nav-toggle");
    if (navToggle) {
      navToggle.addEventListener("click", function () {
        const expanded = navToggle.getAttribute("aria-expanded") === "true";
        navToggle.setAttribute("aria-expanded", String(!expanded));
      });
    }
  }

  function showAlert(container, message, type) {
    if (!container) return;
    container.innerHTML =
      '<p class="alert alert-' +
      (type || "error") +
      '" role="status">' +
      escapeHtml(message) +
      "</p>";
  }

  function escapeHtml(value) {
    return String(value == null ? "" : value)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  global.RISE.layout = {
    mount: mount,
    showAlert: showAlert,
    escapeHtml: escapeHtml,
  };
})(window);
