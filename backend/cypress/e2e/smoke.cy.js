const stamp = Date.now();
const email = `cypresstest_${stamp}@example.com`;
const password = 'TestPass123!';

describe('YojanaMitra smoke', () => {
  it('serves the landing page', () => {
    cy.request('/').its('status').should('eq', 200);
  });

  it('serves the auth and profile setup pages', () => {
    cy.request('/auth.html').its('status').should('eq', 200);
    cy.request('/profile_setup.html').its('status').should('eq', 200);
  });

  it('reports NVIDIA as the active AI provider', () => {
    cy.request('/api/current-ai').then((res) => {
      expect(res.status).to.eq(200);
      expect(res.body.provider).to.eq('nvidia');
    });
  });

  it('registers, logs in, and round-trips profile attributes', () => {
    cy.request('POST', '/api/register', { name: 'Cypress Smoke', email, password, mobile: '9876543210' })
      .its('status').should('eq', 201);
    cy.request('POST', '/api/login', { email, password }).then((res) => {
      expect(res.status).to.eq(200);
    });
    cy.request('/api/v2/profile').then((res) => {
      expect(res.status).to.eq(200);
      expect(res.body.account.email).to.eq(email);
    });
    cy.request('PUT', '/api/v2/profile', {
      attributes: { gender: 'Female', state: 'Kerala', occupation: 'Farmer' },
    }).then((res) => {
      expect(res.status).to.eq(200);
      expect(res.body.ok).to.eq(true);
      expect(res.body.profile.attributes.gender.value).to.eq('female');
      expect(res.body.profile.attributes.state.value).to.eq('kerala');
      expect(res.body.profile.attributes.occupation.value).to.eq('farmer');
    });
    cy.request('PATCH', '/api/v2/profile', { attributes: { annual_income: 300000 } }).then((res) => {
      expect(res.status).to.eq(200);
      expect(res.body.profile.attributes.gender.value).to.eq('female');
      expect(res.body.profile.attributes.annual_income.value).to.eq(300000);
    });
    cy.request('/api/v2/profile/history').then((res) => {
      expect(res.status).to.eq(200);
      expect(res.body.history).to.be.an('array');
    });
  });

  it('rejects an unauthenticated profile read', () => {
    cy.clearCookies();
    cy.request({ url: '/api/v2/profile', failOnStatusCode: false }).then((res) => {
      expect([401, 403]).to.include(res.status);
    });
  });
});
