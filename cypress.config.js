const { defineConfig } = require("cypress");

module.exports = defineConfig({
  allowCypressEnv: false,
  projectId: "jwryj8",

  e2e: {
    baseUrl: "http://127.0.0.1:5057",
    setupNodeEvents(on, config) {
      // implement node event listeners here
    },
  },
});
