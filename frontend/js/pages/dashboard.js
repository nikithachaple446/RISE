(async function () {
  const user = await RISE.auth.requireAuth();
  if (!user) return;
  RISE.layout.mount(user);

  const root = document.getElementById("dashboard-root");
  root.innerHTML = '<p class="muted">Loading your dashboard…</p>';

  try {
    const data = await RISE.api("/dashboard");
    const first = user.full_name.split(" ")[0];
    const modules = {
      ssc: "Explore Intermediate streams and what they lead to.",
      intermediate: "Compare courses, colleges, counselling and career options.",
      degree: "Look at higher study, internships, skills and careers.",
      btech: "Work on skills, internships, resume and interview readiness.",
      other: "Browse general education and career guidance.",
    };
    root.innerHTML =
      '<section class="page-hero">' +
      "<div>" +
      "<p class=\"eyebrow\">Student dashboard</p>" +
      "<h1>Welcome, " +
      RISE.layout.escapeHtml(first) +
      ".</h1>" +
      "<p class=\"hero-text-dark\">You are exploring RISE as a " +
      RISE.layout.escapeHtml(user.education_level_label) +
      " student. " +
      RISE.layout.escapeHtml(modules[user.education_level] || modules.other) +
      "</p>" +
      "</div>" +
      '<div class="progress-card card">' +
      "<p>Skill progress</p>" +
      '<div class="progress-track" aria-hidden="true"><span style="width:' +
      data.progress.percent +
      '%"></span></div>' +
      "<p class=\"muted\">" +
      data.progress.percent +
      "% of recommended skills started or completed</p>" +
      "</div></section>" +
      '<section class="stat-grid">' +
      tile("Educational level", user.education_level_label) +
      tile("Skills completed", data.progress.completed_skills) +
      tile("Active goals", data.active_goals) +
      tile("Interest profile", data.has_identify ? "Saved" : "Not yet") +
      "</section>" +
      "<h2 class=\"section-heading\">Continue where it matters</h2>" +
      '<div class="explore-grid">' +
      actionCard("Guidance", "Level-specific paths, colleges and processes.", "guidance.html") +
      actionCard("Research", "Search courses, colleges, careers and official resources.", "research.html") +
      actionCard("Identify", "A simple interest questionnaire — not a psychometric test.", "identify.html") +
      actionCard("Skill", "Roadmaps, free resources and progress tracking.", "skill.html") +
      actionCard("Evolve", "Goals, next steps and career preparation.", "evolve.html") +
      actionCard("Profile", "Keep your education details up to date.", "profile.html") +
      "</div>" +
      "<h2 class=\"section-heading\">Recommended next steps</h2>" +
      '<ol class="next-steps">' +
      data.next_steps
        .map(function (step) {
          return "<li class=\"card\">" + RISE.layout.escapeHtml(step) + "</li>";
        })
        .join("") +
      "</ol>" +
      '<section class="dashboard-followup"><h2 class="section-heading">Your saved recommendations</h2>' +
      renderRecommendations(data.latest_recommendations) +
      "</section>" +
      '<section class="dashboard-followup"><h2 class="section-heading">Active goals</h2>' +
      renderGoals(data.goal_preview) +
      "</section>";
  } catch (err) {
    root.innerHTML = '<p class="alert alert-error">' + RISE.layout.escapeHtml(err.message) + "</p>";
  }

  function tile(label, value) {
    return (
      '<article class="card stat-card"><p class="muted">' +
      RISE.layout.escapeHtml(label) +
      "</p><p class=\"stat-value\">" +
      RISE.layout.escapeHtml(value) +
      "</p></article>"
    );
  }

  function actionCard(title, text, href) {
    return (
      '<article class="card explore-card"><h3>' +
      title +
      "</h3><p>" +
      text +
      '</p><a class="button button-secondary" href="' +
      href +
      '">Open</a></article>'
    );
  }

  function renderRecommendations(recommendations) {
    if (!recommendations) {
      return '<p class="muted">Complete Identify to save recommendations for your current level.</p>';
    }
    const items = []
      .concat((recommendations.pathways || []).map(function (item) {
        return { category: "Pathway", title: item.title, reason: item.why_recommended };
      }))
      .concat((recommendations.courses || []).map(function (item) {
        return { category: "Course", title: item.name, reason: item.why_recommended };
      }))
      .concat((recommendations.careers || []).map(function (item) {
        return { category: "Career", title: item.name, reason: item.why_recommended };
      }));
    if (!items.length) {
      return '<p class="muted">No saved recommendations are available yet.</p>';
    }
    return (
      '<ul class="plain-list dashboard-recommendations">' +
      items.slice(0, 3).map(function (item) {
        return (
          "<li><p class=\"muted\">" + RISE.layout.escapeHtml(item.category) + "</p><strong>" +
          RISE.layout.escapeHtml(item.title) +
          "</strong><p>" + RISE.layout.escapeHtml(item.reason || "Explore this option alongside your current interests.") + "</p></li>"
        );
      }).join("") +
      "</ul><p><a href=\"identify.html\">Review all saved recommendations</a></p>"
    );
  }

  function renderGoals(goals) {
    if (!goals || !goals.length) {
      return '<p class="muted">No active goals. Add a small next step in Evolve.</p>';
    }
    return (
      '<ul class="plain-list dashboard-goals">' +
      goals.map(function (goal) {
        return "<li><strong>" + RISE.layout.escapeHtml(goal.title) + "</strong>" +
          (goal.notes ? "<p>" + RISE.layout.escapeHtml(goal.notes) + "</p>" : "") +
          "</li>";
      }).join("") +
      "</ul><p><a href=\"evolve.html\">Manage goals</a></p>"
    );
  }
})();
