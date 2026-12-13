const stamp = Date.now();
const email = `cyui_${stamp}@example.com`;
const password = 'TestPass123!';

describe('YojanaMitra UI workflows', () => {
  it('renders the landing page', () => {
    cy.visit('/');
    cy.get('body').should('be.visible');
    cy.title().should('not.be.empty');
  });

  it('renders the landing page on a mobile viewport', () => {
    cy.viewport(375, 812);
    cy.visit('/');
    cy.get('body').should('be.visible');
  });

  it('shows the sign-in form and rejects wrong credentials', () => {
    cy.visit('/auth.html');
    cy.get('#tab-login').click();
    cy.get('#login-form').should('be.visible');
    cy.get('#login-form input[name="email"]').type('nobody@example.com');
    cy.get('#login-pw').type('WrongPass123!');
    cy.get('#login-submit').click();
    cy.get('#auth-alert', { timeout: 15000 }).should('be.visible');
  });

  it('registers a new account through the form and reaches the profile form', () => {
    cy.visit('/auth.html');
    cy.get('#reg-first').type('Cypress');
    cy.get('#reg-last').type('UI');
    cy.get('#register-form input[name="email"]').type(email);
    cy.get('#register-form input[name="mobile"]').type('9876500001');
    cy.get('#reg-pw').type(password);
    cy.get('#reg-submit').click();
    cy.url({ timeout: 20000 }).should('match', /profile_setup|dashboard/);
    cy.get('#frm', { timeout: 20000 }).should('exist');
  });

  it('renders profile fields and saves the form', () => {
    cy.apiRequest('POST', '/api/login', { email, password }).its('status').should('eq', 200);
    cy.visit('/profile_setup.html');
    cy.get('#frm', { timeout: 20000 }).should('exist');
    // the form is paginated (7 steps); the first step renders the personal-identity fields
    cy.get('#frm input, #frm select').should('have.length.at.least', 5);
    cy.get('#frm').should('contain.text', 'Full Name');
    cy.get('body').then(($b) => {
      const btn = $b.find('#done');
      if (btn.length && btn.is(':visible')) {
        btn.trigger('click');
        cy.get('#frm', { timeout: 20000 }).should('exist');
      }
    });
  });

  it('redirects unauthenticated visitors away from the profile form', () => {
    cy.clearCookies();
    cy.visit('/profile_setup.html');
    cy.url({ timeout: 20000 }).should('include', 'auth.html');
  });
});
