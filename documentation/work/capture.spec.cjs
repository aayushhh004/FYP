const { test, expect } = require('../../frontend/node_modules/@playwright/test');
const { resolve } = require('node:path');
const { writeFileSync } = require('node:fs');
const { randomUUID } = require('node:crypto');
test('capture actual WorkBloom screens using a disposable synthetic account', async ({ page }) => {
  const assets = resolve(__dirname, '../assets');
  const capture = async name => {
    await page.evaluate(() => document.fonts.ready);
    await page.screenshot({ path: resolve(assets, name + '.png'), fullPage: true });
  };
  await page.goto('/#/login');
  await expect(page.getByRole('button', { name: 'Sign in', exact: true })).toBeVisible();
  await capture('ui-login');
  await page.getByRole('link', { name: 'Create an account' }).click();
  await expect(page.getByRole('button', { name: 'Create account', exact: true })).toBeVisible();
  await capture('ui-registration');
  await page.getByLabel('Full name').fill('Documentation Demo');
  await page.getByLabel('Email address').fill('documentation-' + randomUUID() + '@example.com');
  const password = 'Disposable-' + randomUUID();
  await page.getByLabel('Password', { exact: true }).fill(password);
  await page.getByLabel('Confirm password').fill(password);
  await page.getByRole('button', { name: 'Create account', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Check your burnout score' })).toBeVisible();
  await page.getByLabel('Gender', { exact: true }).selectOption('Female');
  await page.getByLabel('Company type', { exact: true }).selectOption('Service');
  await page.getByLabel('Work-from-home setup available', { exact: true }).selectOption('Yes');
  await page.getByLabel('Designation code', { exact: true }).selectOption('2');
  await page.getByLabel('Resource allocation', { exact: true }).fill('5');
  await page.getByLabel('Mental fatigue', { exact: true }).fill('6.5');
  await capture('ui-assessment');
  const response = page.waitForResponse(r => r.url().endsWith('/api/assessments') && r.request().method() === 'POST');
  await page.getByRole('button', { name: 'Predict my burnout score' }).click();
  const saved = (await (await response).json()).assessment;
  await expect(page.getByRole('heading', { name: 'Your result', exact: true })).toBeVisible();
  await capture('ui-result');
  await page.getByText('View the information used', { exact: true }).click();
  await capture('ui-result-details');
  await page.getByRole('button', { name: 'Back to prediction form' }).click();
  await page.getByText('Previous results (1)', { exact: true }).click();
  await capture('ui-history');
  await page.getByRole('button', { name: 'Delete result', exact: true }).click();
  await capture('ui-delete-confirmation');
  writeFileSync(resolve(__dirname, 'screenshot-provenance.json'), JSON.stringify({
    captured_at: new Date().toISOString(),
    source: 'Live local React UI and FastAPI prediction using existing trained artifacts',
    account: 'Synthetic disposable documentation account in an isolated temporary SQLite database',
    viewport: { width: 1440, height: 1000 },
    displayed_score: saved.prediction.toFixed(2) + ' / 1',
    prediction: saved.prediction,
    recommendations: saved.recommendations,
    model_name: saved.model_name,
    model_version: saved.model_version,
    inputs: { gender: saved.gender, company_type: saved.company_type, wfh_setup: saved.wfh_setup, designation: saved.designation, resource_allocation: saved.resource_allocation, mental_fatigue: saved.mental_fatigue },
  }, null, 2));
});
