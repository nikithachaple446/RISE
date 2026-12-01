(async function () {
  const user = await RISE.auth.requireAuth();
  if (!user) return;
  RISE.layout.mount(user);

  const form = document.getElementById("identify-form");
  const result = document.getElementById("identify-result");
  form.innerHTML = '<p class="muted" role="status">Loading questionnaire…</p>';

  let questions;
  try {
    questions = await RISE.api("/identify/questions");
  } catch (err) {
    form.innerHTML = "";
    result.innerHTML = '<p class="alert alert-error">' + RISE.layout.escapeHtml(err.message) + "</p>";
    return;
  }
  document.getElementById("identify-disclaimer").textContent = questions.disclaimer;
  form.innerHTML =
    questions.questions
      .map(function (question, index) {
        const options = question.options
          .map(function (option) {
            return (
              "<label class=\"choice\">" +
              '<input type="radio" name="' +
              question.id +
              '" value="' +
              option.id +
              '" required>' +
              "<span>" +
              RISE.layout.escapeHtml(option.label) +
              "</span></label>"
            );
          })
          .join("");
        return (
          '<fieldset class="card padded"><legend>Question ' +
          (index + 1) +
          "</legend><p>" +
          RISE.layout.escapeHtml(question.prompt) +
          "</p>" +
          options +
          "</fieldset>"
        );
      })
      .join("") +
    '<button class="button button-primary" type="submit">Get suggestions</button>';
    const submit = form.querySelector('button[type="submit"]');

  try {
    const latest = await RISE.api("/identify/latest");
    if (latest.session) {
      result.innerHTML = renderRecs(latest.session, "Your last saved suggestions");
    }
  } catch (err) {
    result.innerHTML = '<p class="alert alert-error">' + RISE.layout.escapeHtml(err.message) + "</p>";
  }

  form.addEventListener("submit", async function (event) {
    event.preventDefault();
    const answers = questions.questions.map(function (question) {
      const chosen = form.querySelector('input[name="' + question.id + '"]:checked');
      return { question_id: question.id, option_id: chosen && chosen.value };
    });
    if (answers.some(function (answer) { return !answer.option_id; })) {
      RISE.layout.showAlert(result, "Answer each question before requesting suggestions.");
      return;
    }
    submit.disabled = true;
    submit.textContent = "Saving suggestions…";
    result.innerHTML = '<p class="muted" role="status">Generating and saving your suggestions…</p>';
    try {
      const recs = await RISE.api("/identify/submit", {
        method: "POST",
        body: JSON.stringify({ answers: answers }),
      });
      result.innerHTML = renderRecs(recs, "Suggestions from this session");
      result.scrollIntoView({ behavior: "smooth" });
    } catch (err) {
      result.innerHTML = '<p class="alert alert-error">' + RISE.layout.escapeHtml(err.message) + "</p>";
    } finally {
      submit.disabled = false;
      submit.textContent = "Get suggestions";
    }
  });

  function renderRecs(data, heading) {
    function list(title, items, key) {
      if (!items || !items.length) return "";
      return (
        "<h3>" +
        title +
        "</h3><ul class=\"plain-list\">" +
        items
          .map(function (item) {
            return (
              "<li class=\"recommendation-item\"><strong>" +
              RISE.layout.escapeHtml(item.name || item[key]) +
              "</strong><p>" +
              RISE.layout.escapeHtml(item.description || item.summary || item.city || "") +
              "</p>" +
              (item.why_recommended
                ? '<p class="muted"><strong>Why this suggestion:</strong> ' +
                  RISE.layout.escapeHtml(item.why_recommended) +
                  "</p>"
                : "") +
              (item.roadmap
                ? '<p><strong>Starter roadmap:</strong> ' +
                  RISE.layout.escapeHtml(item.roadmap) +
                  "</p>"
                : "") +
              "</li>"
            );
          })
          .join("") +
        "</ul>"
      );
    }
    return (
      '<article class="card padded">' +
      "<h2>" +
      heading +
      "</h2>" +
      '<p class="alert alert-info">' +
      RISE.layout.escapeHtml(data.disclaimer) +
      "</p>" +
      "<p>Strongest themes: " +
      RISE.layout.escapeHtml((data.top_interests || []).join(", ")) +
      "</p>" +
      list("Pathways to explore", data.pathways, "title") +
      list("Courses to explore", data.courses) +
      list("Career directions", data.careers) +
      (data.colleges && data.colleges.length
        ? list("Colleges to explore (not rankings)", data.colleges)
        : '<p class="muted">No college catalogue entries currently match these course themes. Use Research to broaden your search.</p>') +
      list("Skills to build", data.skills) +
      ((data.next_steps || []).length
        ? "<h3>Suggested next steps</h3><ol class=\"next-steps\">" +
          data.next_steps.map(function (step) {
            return '<li class="card">' + RISE.layout.escapeHtml(step) + "</li>";
          }).join("") +
          "</ol>"
        : "") +
      (!(data.pathways || []).length && !(data.courses || []).length && !(data.careers || []).length && !(data.colleges || []).length && !(data.skills || []).length
        ? '<p class="muted">No recommendations were available for these answers yet.</p>'
        : "") +
      "</article>"
    );
  }
})();
