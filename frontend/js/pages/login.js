(function () {
  const form = document.getElementById("login-form");
  const alertBox = document.getElementById("form-alert");
  const submit = document.getElementById("submit-btn");

  RISE.layout.mount(RISE.auth.getCachedUser());

  if (RISE.auth.getToken()) {
    location.href = "dashboard.html";
    return;
  }

  form.addEventListener("submit", async function (event) {
    event.preventDefault();
    alertBox.innerHTML = "";
    const email = form.email.value.trim();
    const password = form.password.value;
    if (!email || !password) {
      RISE.layout.showAlert(alertBox, "Enter your email and password.");
      return;
    }
    submit.disabled = true;
    submit.textContent = "Signing in…";
    try {
      const data = await RISE.api("/auth/login", {
        method: "POST",
        body: JSON.stringify({ email: email, password: password }),
        allowUnauthorized: true,
      });
      RISE.auth.setToken(data.access_token);
      await RISE.auth.loadUser();
      location.href = "dashboard.html";
    } catch (err) {
      RISE.layout.showAlert(alertBox, err.message || "Could not sign in.");
    } finally {
      if (submit.disabled) {
        submit.disabled = false;
        submit.textContent = "Login";
      }
    }
  });
})();
