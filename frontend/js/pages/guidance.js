(async function () {
  const user = await RISE.auth.requireAuth();
  if (!user) return;
  RISE.layout.mount(user);

  const root = document.getElementById("guidance-root");
  root.innerHTML = '<p class="muted">Loading guidance for your level…</p>';

  try {
    const overview = await RISE.api("/level/overview");
    const extras = await loadExtras(user.education_level);
    root.innerHTML =
      '<section class="page-hero"><div>' +
      '<p class="eyebrow">Level-specific guidance</p>' +
      "<h1>" +
      RISE.layout.escapeHtml(overview.label) +
      "</h1>" +
      "<p class=\"hero-text-dark\">" +
      intro(user.education_level) +
      "</p></div></section>" +
      renderPathways(overview.pathways) +
      extras +
      renderGuides(overview.guides) +
      renderCourses(overview.courses);
  } catch (err) {
    root.innerHTML = '<p class="alert alert-error">' + RISE.layout.escapeHtml(err.message) + "</p>";
  }

  async function loadExtras(level) {
    if (level !== "intermediate") {
      return "";
    }
    const colleges = await RISE.api("/colleges");
    const filters =
      '<form id="college-filters" class="filter-bar">' +
      '<label>Search <input name="q" placeholder="College or city"></label>' +
      '<label>City <input name="city" placeholder="Hyderabad"></label>' +
      '<label>Type <select name="college_type"><option value="">Any</option>' +
      '<option>University / Government</option><option>Institute of National Importance</option>' +
      "<option>Private (unaided) / affiliated</option><option>Public university</option></select></label>" +
      '<button class="button button-primary" type="submit">Filter</button></form>' +
      '<p class="muted">' +
      RISE.layout.escapeHtml(colleges.disclaimer) +
      "</p>" +
      '<div id="college-list">' +
      renderColleges(colleges.items) +
      "</div>";
    document.addEventListener("submit", async function (event) {
      const form = event.target;
      if (!form || form.id !== "college-filters") return;
      event.preventDefault();
      const params = new URLSearchParams();
      if (form.q.value.trim()) params.set("q", form.q.value.trim());
      if (form.city.value.trim()) params.set("city", form.city.value.trim());
      if (form.college_type.value) params.set("college_type", form.college_type.value);
      const list = document.getElementById("college-list");
      const filterButton = form.querySelector('button[type="submit"]');
      filterButton.disabled = true;
      filterButton.textContent = "Filtering…";
      list.textContent = "Loading…";
      try {
        const data = await RISE.api("/colleges?" + params.toString());
        list.innerHTML = renderColleges(data.items);
      } catch (err) {
        list.innerHTML = '<p class="alert alert-error">' +
          RISE.layout.escapeHtml(err.message) +
          "</p>";
      } finally {
        filterButton.disabled = false;
        filterButton.textContent = "Filter";
      }
    });
    return (
      '<section><h2 class="section-heading">Colleges</h2>' +
      "<p class=\"section-intro\">Public identity and official admission routes only. Cut-offs, ranks and fees are not invented. There is no hostel filter.</p>" +
      filters +
      "</section>"
    );
  }

  function intro(level) {
    const text = {
      ssc: "After 10th, the immediate choice is usually an Intermediate stream, a vocational programme, or a diploma. Compare workload and future eligibility — not only the name of a junior college.",
      intermediate: "This stage is about courses, colleges, counselling rules and careers. Use official portals for ranks and fees.",
      degree: "Use this time for internships, skills and a realistic postgraduate or job plan.",
      btech: "Placement, internships, GATE and skills all compete for attention. Track what you can actually practise this semester.",
      other: "Start from the qualification you already have and pick one next credential you can finish.",
    };
    return text[level] || text.other;
  }

  function renderPathways(items) {
    if (!items.length) return "";
    return (
      '<section><h2 class="section-heading">Academic paths</h2><div class="explore-grid">' +
      items
        .map(function (item) {
          return (
            '<article class="card explore-card"><h3>' +
            RISE.layout.escapeHtml(item.title) +
            "</h3><p>" +
            RISE.layout.escapeHtml(item.summary) +
            "</p><details class=\"guidance-details\"><summary>Details and possible next steps</summary><p>" +
            RISE.layout.escapeHtml(item.details) +
            "</p><p><strong>Later options:</strong> " +
            RISE.layout.escapeHtml(item.future_opportunities) +
            "</p></details></article>"
          );
        })
        .join("") +
      "</div></section>"
    );
  }

  function renderGuides(items) {
    if (!items.length) return "";
    return (
      '<section><h2 class="section-heading">Process guides</h2><div class="stack">' +
      items
        .map(function (item) {
          const links = (item.official_links || "")
            .split("\n")
            .filter(Boolean)
            .map(function (url) {
              return '<a href="' + RISE.layout.escapeHtml(url) + '" target="_blank" rel="noopener">' + RISE.layout.escapeHtml(url) + "</a>";
            })
            .join(" · ");
          return (
            '<article class="card padded"><h3>' +
            RISE.layout.escapeHtml(item.title) +
            "</h3><p>" +
            RISE.layout.escapeHtml(item.content) +
            "</p><p class=\"muted\">Official: " +
            links +
            "</p></article>"
          );
        })
        .join("") +
      "</div></section>"
    );
  }

  function renderCourses(items) {
    if (!items.length) return "";
    return (
      '<section><h2 class="section-heading">Related courses</h2><div class="explore-grid">' +
      items
        .map(function (item) {
          return (
            '<article class="card explore-card"><h3>' +
            RISE.layout.escapeHtml(item.name) +
            "</h3><p>" +
            RISE.layout.escapeHtml(item.description) +
            "</p><details class=\"guidance-details\"><summary>Eligibility, skills and careers</summary><p><strong>Eligibility:</strong> " +
            RISE.layout.escapeHtml(item.eligibility) +
            "</p><p><strong>Careers:</strong> " +
            RISE.layout.escapeHtml(item.careers) +
            "</p><p><strong>Skills to explore:</strong> " +
            RISE.layout.escapeHtml(item.skills) +
            "</p></details></article>"
          );
        })
        .join("") +
      "</div></section>"
    );
  }

  function renderColleges(items) {
    if (!items.length) return '<p class="muted">No colleges matched those filters.</p>';
    return (
      '<div class="stack">' +
      items
        .map(function (item) {
          return (
            '<article class="card padded">' +
            "<h3>" +
            RISE.layout.escapeHtml(item.name) +
            "</h3>" +
            "<p class=\"muted\">" +
            RISE.layout.escapeHtml(item.city + ", " + item.state) +
            " · " +
            RISE.layout.escapeHtml(item.college_type) +
            "</p><details class=\"guidance-details\"><summary>Admission, eligibility and costs</summary><p><strong>Admission routes:</strong> " +
            RISE.layout.escapeHtml(item.admission_routes) +
            "</p>" +
            "<p><strong>Eligibility:</strong> " +
            RISE.layout.escapeHtml(item.eligibility) +
            "</p>" +
            "<p><strong>Cut-offs / ranks:</strong> " +
            RISE.layout.escapeHtml(item.cutoff_note) +
            "</p>" +
            "<p><strong>Management / Category-B:</strong> " +
            RISE.layout.escapeHtml(item.management_quota_note) +
            "</p>" +
            "<p><strong>Fees:</strong> " +
            RISE.layout.escapeHtml(item.fee_note) +
            "</p></details>" +
            '<p><a class="button button-secondary" href="' +
            RISE.layout.escapeHtml(item.official_url) +
            '" target="_blank" rel="noopener">Official website</a></p>' +
            "</article>"
          );
        })
        .join("") +
      "</div>"
    );
  }
})();
