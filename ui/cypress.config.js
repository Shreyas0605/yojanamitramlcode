const { defineConfig } = require("cypress");

module.exports = defineConfig({
  allowCypressEnv: false,
  projectId: "jwryj8",
  env: {
    YM_API_URL: "http://localhost:5000",
  },

  e2e: {
    // Static UI host; the API defaults to http://localhost:5000 (see support/api-url.js).
    baseUrl: "http://127.0.0.1:8080",
    setupNodeEvents(on, config) {
      // implement node event listeners here
    },
  },
});
