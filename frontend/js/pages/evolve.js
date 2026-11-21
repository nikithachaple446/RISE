(async function () {
  const user = await RISE.auth.requireAuth();
  if (!user) return;
  RISE.layout.mount(user);

  const summary = document.getElementById("evolve-summary");
  const list = document.getElementById("goal-list");
  const form = document.getElementById("goal-form");
  const alertBox = document.getElementById("form-alert");

  async function refresh() {
    const [dash, goals, progress] = await Promise.all([
      RISE.api("/dashboard"),
      RISE.api("/goals"),
      RISE.api("/progress"),
    ]);
    summary.innerHTML =
      '<div class="stat-grid">' +
      '<article class="card stat-card"><p class="muted">Skill completion</p><p class="stat-value">' +
      dash.progress.percent +
      "%</p></article>" +
      '<article class="card stat-card"><p class="muted">Active goals</p><p class="stat-value">' +
      dash.active_goals +
      "</p></article>" +
      '<article class="card stat-card"><p class="muted">Skills in progress</p><p class="stat-value">' +
      dash.progress.in_progress_skills +
      "</p></article></div>" +
      "<h2 class=\"section-heading\">Career preparation</h2>" +
      '<ol class="next-steps">' +
      dash.next_steps
        .map(function (step) {
          return "<li class=\"card\">" + RISE.layout.escapeHtml(step) + "</li>";
        })
        .join("") +
      "</ol>" +
      '<p class="muted">Tracked skills: ' +
      progress.items
        .filter(function (item) {
          return item.status !== "not_started";
        })
        .map(function (item) {
          return item.name + " (" + item.status.replace("_", " ") + ")";
        })
        .join(", ") +
      "</p>";

    if (!goals.items.length) {
      list.innerHTML = '<p class="muted">No goals yet. Add one you can finish this month.</p>';
      return;
    }
    list.innerHTML = goals.items
      .map(function (goal) {
        return (
          '<article class="card padded" data-goal="' +
          goal.id +
          '"><h3>' +
          RISE.layout.escapeHtml(goal.title) +
          "</h3><p>" +
          RISE.layout.escapeHtml(goal.notes || "") +
          '</p><p class="muted">Status: ' +
          RISE.layout.escapeHtml(goal.status) +
          "</p>" +
          (goal.status === "active"
            ? '<button class="button button-secondary" data-complete type="button">Mark complete</button> '
            : "") +
          '<button class="button button-ghost" data-delete type="button">Remove</button></article>'
        );
      })
      .join("");

    list.querySelectorAll("[data-goal]").forEach(function (card) {
      const id = card.getAttribute("data-goal");
      const complete = card.querySelector("[data-complete]");
      const remove = card.querySelector("[data-delete]");
      if (complete) {
        complete.addEventListener("click", async function () {
          await RISE.api("/goals/" + id, { method: "PUT", body: JSON.stringify({ status: "completed" }) });
          await refresh();
        });
      }
      remove.addEventListener("click", async function () {
        await RISE.api("/goals/" + id, { method: "DELETE" });
        await refresh();
      });
    });
  }

  form.addEventListener("submit", async function (event) {
    event.preventDefault();
    try {
      await RISE.api("/goals", {
        method: "POST",
        body: JSON.stringify({
          title: form.title.value.trim(),
          notes: form.notes.value.trim(),
        }),
      });
      form.reset();
      RISE.layout.showAlert(alertBox, "Goal added.", "success");
      await refresh();
    } catch (err) {
      RISE.layout.showAlert(alertBox, err.message);
    }
  });

  refresh().catch(function (err) {
    summary.innerHTML = '<p class="alert alert-error">' + RISE.layout.escapeHtml(err.message) + "</p>";
  });
})();
