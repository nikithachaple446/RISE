(function (global) {
  function messageFromError(data, fallback) {
    if (!data) return fallback;
    if (typeof data.detail === "string") return data.detail;
    if (Array.isArray(data.detail)) {
      return data.detail
        .map(function (item) {
          return item.msg || JSON.stringify(item);
        })
        .join(" ");
    }
    return fallback;
  }

  async function api(path, options) {
    const opts = options || {};
    const headers = Object.assign({ Accept: "application/json" }, opts.headers || {});
    if (opts.body && !(opts.body instanceof FormData) && !headers["Content-Type"]) {
      headers["Content-Type"] = "application/json";
    }
    const token = localStorage.getItem("rise_token");
    if (token) {
      headers.Authorization = "Bearer " + token;
    }
    const response = await fetch(global.RISE.apiBase + path, Object.assign({}, opts, { headers: headers }));
    const text = await response.text();
    let data = null;
    if (text) {
      try {
        data = JSON.parse(text);
      } catch (err) {
        data = { detail: text };
      }
    }
    if (response.status === 401 && !opts.allowUnauthorized) {
      localStorage.removeItem("rise_token");
      localStorage.removeItem("rise_user");
      if (!/login\.html$/.test(global.location.pathname)) {
        global.location.href = "login.html";
      }
    }
    if (!response.ok) {
      const error = new Error(messageFromError(data, "Request failed."));
      error.status = response.status;
      error.data = data;
      throw error;
    }
    return data;
  }

  global.RISE.api = api;
})(window);
