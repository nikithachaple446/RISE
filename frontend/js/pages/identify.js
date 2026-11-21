(async function () {
  const user = await RISE.auth.requireAuth();
  if (!user) return;
  RISE.layout.mount(user);

  const form = document.getElementById("identify-form");
  const result = document.getElementById("identify-result");

  const questions = await RISE.api("/identify/questions");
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

  try {
    const latest = await RISE.api("/identify/latest");
    if (latest.session) {
      result.innerHTML = renderRecs(latest.session, "Your last saved suggestions");
    }
  } catch (err) {
    result.innerHTML = "";
  }

  form.addEventListener("submit", async function (event) {
    event.preventDefault();
    const answers = questions.questions.map(function (question) {
      const chosen = form.querySelector('input[name="' + question.id + '"]:checked');
      return { question_id: question.id, option_id: chosen.value };
    });
    const recs = await RISE.api("/identify/submit", {
      method: "POST",
      body: JSON.stringify({ answers: answers }),
    });
    result.innerHTML = renderRecs(recs, "Suggestions from this session");
    result.scrollIntoView({ behavior: "smooth" });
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
              "<li class=\"card padded\"><strong>" +
              RISE.layout.escapeHtml(item.name || item[key]) +
              "</strong><p>" +
              RISE.layout.escapeHtml(item.description || "") +
              "</p></li>"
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
      list("Courses to explore", data.courses) +
      list("Career directions", data.careers) +
      list("Skills to build", data.skills) +
      "</article>"
    );
  }
})();
