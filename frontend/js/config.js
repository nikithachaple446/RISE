(function (global) {
  const { protocol, port } = global.location;
  const separateFrontend = protocol === "file:" || (port && port !== "8000");
  global.RISE = {
    apiBase:
      global.RISE_API_BASE ||
      (separateFrontend ? "http://127.0.0.1:8000/api" : "/api"),
    levels: {
      ssc: "10th / SSC",
      intermediate: "Intermediate",
      degree: "Degree",
      btech: "B.Tech",
      other: "Other",
    },
  };
})(window);
