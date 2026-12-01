(async function () {
  const user = await RISE.auth.requireAuth();
  if (!user) return;
  RISE.layout.mount(user);

  const form = document.getElementById("research-form");
  const results = document.getElementById("research-results");
  const searchButton = form.querySelector('button[type="submit"]');
  let searching = false;

  async function runSearch() {
    if (searching) return;
    searching = true;
    searchButton.disabled = true;
    searchButton.textContent = "Searching…";
    const q = form.q.value.trim();
    const kind = form.kind.value;
    results.innerHTML = '<p class="muted">Searching…</p>';
    try {
      const data = await RISE.api("/research/search?q=" + encodeURIComponent(q) + "&kind=" + encodeURIComponent(kind));
      const blocks = [];
      if (data.results.courses.length) {
        blocks.push(section("Courses", data.results.courses.map(function (item) {
          return "<article class=\"card padded\"><h3>" + RISE.layout.escapeHtml(item.name) + "</h3><p class=\"muted\">" + RISE.layout.escapeHtml(item.category) + "</p><p>" + RISE.layout.escapeHtml(item.summary) + "</p></article>";
        }).join("")));
      }
      if (data.results.colleges.length) {
        blocks.push(section("Colleges", data.results.colleges.map(function (item) {
          return "<article class=\"card padded\"><h3>" + RISE.layout.escapeHtml(item.name) + "</h3><p class=\"muted\">" + RISE.layout.escapeHtml(item.city + ", " + item.state) + " · " + RISE.layout.escapeHtml(item.college_type) + '</p><p><a href="' + RISE.layout.escapeHtml(item.official_url) + '" target="_blank" rel="noopener">Official site</a></p></article>';
        }).join("")));
      }
      if (data.results.careers.length) {
        blocks.push(section("Careers", data.results.careers.map(function (item) {
          return "<article class=\"card padded\"><h3>" + RISE.layout.escapeHtml(item.name) + "</h3><p>" + RISE.layout.escapeHtml(item.summary) + "</p></article>";
        }).join("")));
      }
      if (data.results.resources.length) {
        blocks.push(section("Resources", data.results.resources.map(function (item) {
          return "<article class=\"card padded\"><h3>" + RISE.layout.escapeHtml(item.title) + "</h3><p class=\"muted\">" + RISE.layout.escapeHtml(item.category) + " · " + RISE.layout.escapeHtml(item.provider || "") + '</p><p><a href="' + RISE.layout.escapeHtml(item.url) + '" target="_blank" rel="noopener">Open resource</a></p></article>';
        }).join("")));
      }
      results.innerHTML =
        '<p class="muted">' +
        RISE.layout.escapeHtml(data.disclaimer) +
        "</p>" +
        (blocks.join("") || '<p class="muted">No matches. Try a broader word such as engineering, commerce, or counselling.</p>');
    } finally {
      searching = false;
      searchButton.disabled = false;
      searchButton.textContent = "Search";
    }
  }

  function section(title, html) {
    return '<section><h2 class="section-heading">' + title + '</h2><div class="stack">' + html + "</div></section>";
  }

  form.addEventListener("submit", function (event) {
    event.preventDefault();
    runSearch().catch(function (err) {
      results.innerHTML = '<p class="alert alert-error">' + RISE.layout.escapeHtml(err.message) + "</p>";
    });
  });

  runSearch().catch(function (err) {
    results.innerHTML = '<p class="alert alert-error">' + RISE.layout.escapeHtml(err.message) + "</p>";
  });
})();
