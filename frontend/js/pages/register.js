(function () {
  const form = document.getElementById("register-form");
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
    const payload = {
      full_name: form.full_name.value.trim(),
      email: form.email.value.trim(),
      password: form.password.value,
      confirm_password: form.confirm_password.value,
      education_level: form.education_level.value,
    };
    if (payload.full_name.length < 2) {
      RISE.layout.showAlert(alertBox, "Enter your full name.");
      return;
    }
    if (!payload.education_level) {
      RISE.layout.showAlert(alertBox, "Select your educational level.");
      return;
    }
    if (payload.password.length < 8) {
      RISE.layout.showAlert(alertBox, "Password must be at least 8 characters.");
      return;
    }
    if (new TextEncoder().encode(payload.password).length > 72) {
      RISE.layout.showAlert(alertBox, "Password must be at most 72 UTF-8 bytes.");
      return;
    }
    if (payload.password !== payload.confirm_password) {
      RISE.layout.showAlert(alertBox, "Password and confirm password do not match.");
      return;
    }
    submit.disabled = true;
    submit.textContent = "Creating account…";
    try {
      const data = await RISE.api("/auth/register", {
        method: "POST",
        body: JSON.stringify(payload),
        allowUnauthorized: true,
      });
      RISE.auth.setToken(data.access_token);
      await RISE.auth.loadUser();
      location.href = "dashboard.html";
    } catch (err) {
      RISE.layout.showAlert(alertBox, err.message || "Could not create the account.");
    } finally {
      if (submit.disabled) {
        submit.disabled = false;
        submit.textContent = "Create account";
      }
    }
  });
})();
