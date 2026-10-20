import { test, expect } from '@playwright/test';

async function login(page, username) {
  await page.goto('/login/');
  await page.getByLabel('Username', {exact: true}).fill(username);
  await page.getByLabel('Password', {exact: true}).fill('FixtureOnly-2340');
  await page.getByRole('button', {name: /sign in/i}).click();
  await expect(page).toHaveURL(/\/$/);
}

test('saved search persists, reports new matches, and supports read and delete', async ({page, browser}) => {
  await login(page, 'discovery-recruiter');
  await page.goto('/candidates/');
  await page.getByRole('form', {name: 'Search candidates'}).getByRole('searchbox', {name: 'Skills', exact: true}).fill('Go');
  await page.getByRole('button', {name: 'Search', exact: true}).click();
  await page.getByLabel('Search name', {exact: true}).fill('Go developers');
  await page.getByRole('button', {name: 'Save this search'}).click();
  await expect(page.getByRole('link', {name: 'Go developers', exact: true})).toBeVisible();
  await page.reload();
  await page.getByRole('link', {name: 'Go developers', exact: true}).click();
  await expect(page.getByRole('searchbox', {name: 'Skills', exact: true})).toHaveValue('Go');

  const candidateContext = await browser.newContext();
  try {
    const candidatePage = await candidateContext.newPage();
    await login(candidatePage, 'future-match');
    await candidatePage.goto('/accounts/profile/edit/');
    await candidatePage.getByLabel('Skills', {exact: true}).fill('Go');
    await candidatePage.getByRole('button', {name: 'Save Profile'}).click();
    await expect(candidatePage).toHaveURL(/\/accounts\/profile\/$/);
    await page.goto('/notifications/');
    const alerts = page.getByRole('region', {name: 'Saved search notifications'});
    await expect(alerts.getByRole('link', {name: 'future-match', exact: true})).toBeVisible();
    await expect(page.getByRole('link', {name: 'Notifications (1 new matches)'})).toBeVisible();
    await page.goto('/candidates/saved-searches/');
    await page.getByRole('button', {name: 'Mark matches read'}).click();
    await expect(page.getByText('No new matches.', {exact: true})).toBeVisible();
    await page.getByRole('button', {name: 'Delete search'}).click();
    await expect(page.getByText('No saved searches.', {exact: false})).toBeVisible();
  } finally {
    await candidateContext.close();
  }
});

test('applicant map clusters unique applicants, filters jobs, and keeps missing locations', async ({page}) => {
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  await login(page, 'discovery-recruiter');
  await page.goto('/candidates/applicant-map/');
  await expect(page.locator('#applicant-map-count')).toHaveText('2 mapped applicants · 1 without a map location · 3 total');
  await expect(page.locator('.applicant-cluster')).toHaveCount(1);
  await expect(page.locator('.applicant-cluster')).toHaveText('2');
  await page.locator('.applicant-cluster').click();
  await expect(page.locator('[data-applicant-id]:visible')).toHaveCount(2);
  await page.getByRole('button', {name: 'Show all applicants'}).click();
  await expect(page.locator('[data-applicant-id]:visible')).toHaveCount(3);
  await page.getByLabel('Job posting').selectOption({label: 'Map fixture two'});
  await page.getByRole('button', {name: 'Apply job filter'}).click();
  await expect(page.locator('#applicant-map-count')).toHaveText('1 mapped applicant · 0 without a map location · 1 total');
  await page.setViewportSize({width:390,height:844});
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  await page.screenshot({path:'test-results/applicant-map-mobile.png', fullPage:true});
  expect(errors).toEqual([]);
});

test('map library failure preserves applicant list and profile coordinate editing', async ({page}) => {
  await page.route('**/leaflet.js', route => route.abort());
  await login(page, 'discovery-recruiter');
  await page.goto('/candidates/applicant-map/');
  await expect(page.locator('#applicant-map-message')).toContainText('map could not load');
  await expect(page.locator('[data-applicant-id]:visible')).toHaveCount(3);
  await page.getByRole('button', {name:'Sign out'}).click();
  await login(page, 'unmapped-applicant');
  await page.goto('/accounts/profile/edit/');
  await expect(page.locator('#location-status')).toContainText('map could not load');
  await page.getByLabel('Latitude:', {exact:true}).fill('0');
  await page.getByLabel('Longitude:', {exact:true}).fill('0');
  await page.getByRole('button', {name:'Save Profile'}).click();
  await page.goto('/accounts/profile/edit/');
  await expect(page.getByLabel('Latitude:', {exact:true})).toHaveValue('0.0');
  await page.getByLabel('Latitude:', {exact:true}).fill('');
  await page.getByLabel('Longitude:', {exact:true}).fill('');
  await page.getByRole('button', {name:'Save Profile'}).click();
});


test('applicant map keeps its height with a cached pre-discovery base stylesheet', async ({page}) => {
  await page.route('**/base.css?*', async route => {
    const response = await route.fetch();
    const css = (await response.text()).split('.saved-search-form {')[0];
    await route.fulfill({response, body: css});
  });
  await login(page, 'discovery-recruiter');
  await page.goto('/candidates/applicant-map/');
  await expect(page.locator('#applicant-map')).toHaveCSS('height', '420px');
  await expect(page.locator('.applicant-cluster')).toBeVisible();
  await page.setViewportSize({width:390,height:844});
  await expect(page.locator('#applicant-map')).toHaveCSS('height', '340px');
});

test('blocked applicant tiles report an error while clusters and applicants remain usable', async ({page}) => {
  await page.route('https://*.tile.openstreetmap.fr/**', route => route.fulfill({status:403, body:'Access blocked'}));
  await login(page, 'discovery-recruiter');
  await page.goto('/candidates/applicant-map/');
  await expect(page.locator('#applicant-map-message')).toContainText('Map tiles could not load');
  await expect(page.locator('.applicant-cluster')).toHaveText('2');
  await page.locator('.applicant-cluster').click();
  await expect(page.locator('[data-applicant-id]:visible')).toHaveCount(2);
  await page.getByRole('button', {name:'Show all applicants'}).click();
  await expect(page.locator('[data-applicant-id]:visible')).toHaveCount(3);
});
