(function () {
  const user = RISE.auth.getCachedUser();
  RISE.layout.mount(user && RISE.auth.getToken() ? user : null);
})();
