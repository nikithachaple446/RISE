(function (global) {
  function getToken() {
    return localStorage.getItem("rise_token");
  }

  function setToken(token) {
    localStorage.setItem("rise_token", token);
  }

  function clearToken() {
    localStorage.removeItem("rise_token");
    localStorage.removeItem("rise_user");
  }

  function setUser(user) {
    localStorage.setItem("rise_user", JSON.stringify(user));
  }

  function getCachedUser() {
    try {
      return JSON.parse(localStorage.getItem("rise_user") || "null");
    } catch (err) {
      return null;
    }
  }

  async function loadUser() {
    if (!getToken()) return null;
    const user = await global.RISE.api("/auth/me");
    setUser(user);
    return user;
  }

  async function requireAuth() {
    if (!getToken()) {
      global.location.href = "login.html";
      return null;
    }
    try {
      return await loadUser();
    } catch (err) {
      clearToken();
      global.location.href = "login.html";
      return null;
    }
  }

  function logout() {
    clearToken();
    global.location.href = "index.html";
  }

  global.RISE.auth = {
    getToken: getToken,
    setToken: setToken,
    clearToken: clearToken,
    setUser: setUser,
    getCachedUser: getCachedUser,
    loadUser: loadUser,
    requireAuth: requireAuth,
    logout: logout,
  };
})(window);
