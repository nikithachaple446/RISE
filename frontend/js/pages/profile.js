(async function () {
  const user = await RISE.auth.requireAuth();
  if (!user) return;
  RISE.layout.mount(user);

  const form = document.getElementById("profile-form");
  const alertBox = document.getElementById("form-alert");
  const submit = document.getElementById("submit-btn");
  let profileLoaded = false;

  try {
    const profile = await RISE.api("/profile");
    form.full_name.value = profile.user.full_name || "";
    form.email.value = profile.user.email || "";
    form.education_level.value = profile.user.education_level || "";
    form.phone.value = profile.phone || "";
    form.city.value = profile.city || "";
    form.state.value = profile.state || "";
    form.school_name.value = profile.school_name || "";
    form.board.value = profile.board || "";
    form.year_of_passing.value = profile.year_of_passing || "";
    form.stream.value = profile.stream || "";
    form.bio.value = profile.bio || "";
    form.interests.value = profile.interests || "";
    profileLoaded = true;
  } catch (err) {
    RISE.layout.showAlert(alertBox, err.message);
  }

  form.addEventListener("submit", async function (event) {
    event.preventDefault();
    if (!profileLoaded) {
      RISE.layout.showAlert(alertBox, "Profile data is not ready yet. Reload the page and try again.");
      return;
    }
    if (form.full_name.value.trim().length < 2) {
      RISE.layout.showAlert(alertBox, "Enter your full name.");
      return;
    }
    submit.disabled = true;
    try {
      const updated = await RISE.api("/profile", {
        method: "PUT",
        body: JSON.stringify({
          full_name: form.full_name.value.trim(),
          education_level: form.education_level.value,
          phone: form.phone.value.trim(),
          city: form.city.value.trim(),
          state: form.state.value.trim(),
          school_name: form.school_name.value.trim(),
          board: form.board.value.trim(),
          year_of_passing: form.year_of_passing.value.trim(),
          stream: form.stream.value.trim(),
          bio: form.bio.value.trim(),
          interests: form.interests.value.trim(),
        }),
      });
      RISE.auth.setUser(updated.user);
      RISE.layout.showAlert(alertBox, "Profile saved.", "success");
      RISE.layout.mount(updated.user);
    } catch (err) {
      RISE.layout.showAlert(alertBox, err.message);
    } finally {
      submit.disabled = false;
    }
  });
})();
