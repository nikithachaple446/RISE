(async function () {
  const user = await RISE.auth.requireAuth();
  if (!user) return;
  RISE.layout.mount(user);

  const root = document.getElementById("skill-root");
  try {
    await render();
  } catch (err) {
    root.innerHTML = '<p class="alert alert-error">' + RISE.layout.escapeHtml(err.message) + "</p>";
  }

  async function render() {
    root.innerHTML = '<p class="muted">Loading skills…</p>';
    const [skills, progress, resources] = await Promise.all([
      RISE.api("/skills"),
      RISE.api("/progress"),
      RISE.api("/resources?category=learning"),
    ]);
    const statusById = {};
    progress.items.forEach(function (item) {
      statusById[item.skill_id] = item.status;
    });
    const groups = { technical: [], "non-technical": [] };
    skills.items.forEach(function (skill) {
      (groups[skill.category] || (groups[skill.category] = [])).push(skill);
    });
    root.innerHTML =
      '<p class="section-intro">Track skills that fit your level. Free resources are official or well-known public sites — certificates are optional practice, not job guarantees.</p>' +
      (!skills.items.length ? '<p class="muted">No skills are currently listed for your level.</p>' : "") +
      Object.keys(groups)
        .map(function (category) {
          if (!groups[category].length) return "";
          return (
            "<h2 class=\"section-heading\">" +
            category +
            " skills</h2><div class=\"stack\">" +
            groups[category]
              .map(function (skill) {
                const status = statusById[skill.id] || "not_started";
                const related = resources.items.filter(function (item) {
                  return item.skill_name === skill.name;
                });
                return (
                  '<article class="card padded" data-skill="' +
                  skill.id +
                  '"><h3>' +
                  RISE.layout.escapeHtml(skill.name) +
                  "</h3><p>" +
                  RISE.layout.escapeHtml(skill.description) +
                  "</p><p><strong>Roadmap:</strong> " +
                  RISE.layout.escapeHtml(skill.roadmap) +
                  '</p><label>Progress <select class="status-select" data-saved-status="' + status + '">' +
                  option("not_started", "Not started", status) +
                  option("in_progress", "In progress", status) +
                  option("completed", "Completed", status) +
                  "</select></label>" +
                  '<p class="skill-feedback muted" role="status"></p>' +
                  (related.length
                    ? "<ul class=\"plain-list\">" +
                      related
                        .map(function (item) {
                          return (
                            '<li><a href="' +
                            RISE.layout.escapeHtml(item.url) +
                            '" target="_blank" rel="noopener">' +
                            RISE.layout.escapeHtml(item.title) +
                            "</a></li>"
                          );
                        })
                        .join("") +
                      "</ul>"
                    : "") +
                  "</article>"
                );
              })
              .join("") +
            "</div>"
          );
        })
        .join("") +
      '<h2 class="section-heading">More free resources</h2><div class="explore-grid">' +
      (resources.items.length
        ? resources.items
            .map(function (item) {
              return (
                '<article class="card explore-card"><h3>' +
                RISE.layout.escapeHtml(item.title) +
                "</h3><p>" +
                RISE.layout.escapeHtml(item.description) +
                '</p><a class="button button-secondary" href="' +
                RISE.layout.escapeHtml(item.url) +
                '" target="_blank" rel="noopener">Open</a></article>'
              );
            })
            .join("")
        : '<p class="muted">No learning resources match your level yet.</p>') +
      "</div>";

    root.querySelectorAll("[data-skill]").forEach(function (card) {
      card.querySelector("select").addEventListener("change", async function (event) {
        const select = event.target;
        const previous = select.dataset.savedStatus;
        const feedback = card.querySelector(".skill-feedback");
        select.disabled = true;
        feedback.textContent = "Saving…";
        try {
          await RISE.api("/progress/" + card.getAttribute("data-skill"), {
            method: "PUT",
            body: JSON.stringify({ status: select.value }),
          });
          select.dataset.savedStatus = select.value;
          feedback.textContent = "Progress saved.";
        } catch (err) {
          select.value = previous;
          feedback.textContent = err.message;
        } finally {
          select.disabled = false;
        }
      });
    });
  }

  function option(value, label, current) {
    return (
      '<option value="' +
      value +
      '"' +
      (value === current ? " selected" : "") +
      ">" +
      label +
      "</option>"
    );
  }
})();
