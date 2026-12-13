// Cypress specs run against the static UI host; the Flask API is a separate origin.
// Set it with `CYPRESS_YM_API_URL` (defaults to the local API on port 5000).
const API = (Cypress.env('YM_API_URL') || 'http://localhost:5000').replace(/\/+$/, '');

Cypress.Commands.add('apiUrl', (path) => `${API}${path}`);

// `cy.request` with cookies shared across calls, so register -> login -> profile works
// cross-origin the same way the browser does with `credentials: 'include'`.
Cypress.Commands.add('apiRequest', (method, path, body) => {
  const options = { method, url: `${API}${path}`, withCredentials: true };
  if (body !== undefined) options.body = body;
  return cy.request(options);
});
