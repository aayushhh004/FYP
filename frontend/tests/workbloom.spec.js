import { test, expect } from "@playwright/test";
const password = "A-real-test-password-123";
async function register(page) {
  const email = "employee-" + crypto.randomUUID() + "@example.com";
  await page.goto("/#/register");
  await page.getByLabel("Full name").fill("Alex Morgan");
  await page.getByLabel("Email address").fill(email);
  await page.getByLabel("Password", { exact: true }).fill(password);
  await page.getByLabel("Confirm password").fill(password);
  await page.getByRole("button", { name: "Create account", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Check your burnout score" })).toBeVisible();
  return email;
}
async function fill(page) {
  await page.getByLabel("Gender", {exact: true}).selectOption("Female");
  await page.getByLabel("Company type", {exact: true}).selectOption("Service");
  await page.getByLabel("Work-from-home setup available", {exact: true}).selectOption("Yes");
  await page.getByLabel("Designation code", {exact: true}).selectOption("2");
  await page.getByLabel("Resource allocation", {exact: true}).fill("5");
  await page.getByLabel("Mental fatigue", {exact: true}).fill("6.5");
}
test("one form predicts, saves advice, and restores history after login", async ({page}, info) => {
  const email = await register(page);
  await fill(page);
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBeTruthy();
  await page.screenshot({path: info.outputPath("prediction-form.png"), fullPage:true});
  const response = page.waitForResponse(r => r.url().endsWith("/api/assessments") && r.request().method() === "POST");
  await page.getByRole("button", {name:"Predict my burnout score"}).click();
  const saved = (await (await response).json()).assessment;
  await expect(page.locator(".burn-value")).toHaveText(saved.prediction.toFixed(2) + " / 1");
  await expect(page.getByText(saved.recommendations.items[0], {exact:true})).toBeVisible();
  await page.screenshot({path: info.outputPath("prediction-result.png"), fullPage:true});
  await page.getByRole("button", {name:"Back to prediction form"}).click();
  for (const [label, value] of [["Gender", "Female"], ["Company type", "Service"], ["Work-from-home setup available", "Yes"], ["Designation code", "2"], ["Resource allocation", "5"], ["Mental fatigue", "6.5"]]) {
    await expect(page.getByLabel(label, {exact:true})).toHaveValue(value);
  }
  await page.getByText("Previous results (1)", {exact:true}).click();
  await page.getByRole("button", {name:/Burnout score/}).click();
  await page.getByRole("link", {name:"WorkBloom home"}).click();
  await expect(page.getByRole("heading", {name:"Check your burnout score"})).toBeVisible();
  await expect(page.getByLabel("Mental fatigue", {exact:true})).toHaveValue("6.5");
  await page.getByRole("button", {name:"Sign out"}).click();
  await page.getByLabel("Email address").fill(email);
  await page.getByLabel("Password", {exact:true}).fill(password);
  await page.getByRole("button", {name:"Sign in",exact:true}).click();
  await expect(page.getByLabel("Mental fatigue", {exact:true})).toHaveValue("");
  await page.getByText("Previous results (1)", {exact:true}).click();
  await page.getByRole("button", {name: new RegExp("Burnout score " + saved.prediction.toFixed(2) + " / 1")}).click();
  await expect(page.locator(".burn-value")).toHaveText(saved.prediction.toFixed(2) + " / 1");
});

test("deletion requires confirmation, handles failure, and persists after reload", async ({page}, info) => {
  await register(page); await fill(page);
  await page.getByRole("button", {name:"Predict my burnout score"}).click();
  await page.getByRole("button", {name:"Back to prediction form"}).click();
  await page.getByText("Previous results (1)", {exact:true}).click();
  let deleteRequests = 0;
  page.on("request", request => { if (request.method() === "DELETE") deleteRequests++; });
  await page.getByRole("button", {name:"Delete result", exact:true}).click();
  await expect(page.getByRole("group", {name:"Confirm result deletion"})).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBeTruthy();
  await page.screenshot({path: info.outputPath("delete-confirmation.png"), fullPage:true});
  await page.getByRole("button", {name:"Cancel", exact:true}).click();
  expect(deleteRequests).toBe(0);
  await expect(page.locator("[data-result-id]")).toHaveCount(1);
  await page.getByRole("button", {name:"Delete result", exact:true}).click();
  await page.route("**/api/assessments/*", route => route.fulfill({status:503, contentType:"application/json", body:JSON.stringify({detail:"Unable to delete right now. Try again."})}));
  await page.getByRole("button", {name:"Delete permanently"}).click();
  await expect(page.getByRole("alert")).toHaveText("Unable to delete right now. Try again.");
  await expect(page.locator("[data-result-id]")).toHaveCount(1);
  await page.unroute("**/api/assessments/*");
  await page.getByRole("button", {name:"Delete permanently"}).click();
  await expect(page.getByRole("status")).toHaveText("Result deleted.");
  await expect(page.locator("[data-result-id]")).toHaveCount(0);
  await expect(page.getByText("No saved results yet.", {exact:true})).toBeVisible();
  await page.reload();
  await page.getByText("Previous results (0)", {exact:true}).click();
  await expect(page.getByText("No saved results yet.", {exact:true})).toBeVisible();
});
test("validation and server failure keep the form answers", async ({page}) => {
  await register(page); await fill(page);
  await page.getByLabel("Mental fatigue", {exact:true}).fill("11");
  await page.getByRole("button", {name:"Predict my burnout score"}).click();
  await expect(page.locator(".burn-value")).toHaveCount(0);
  await page.getByLabel("Mental fatigue", {exact:true}).fill("6.5");
  await page.route("**/api/assessments", route => route.fulfill({status:503, contentType:"application/json", body:JSON.stringify({detail:"The trained model is unavailable."})}));
  await page.getByRole("button", {name:"Predict my burnout score"}).click();
  await expect(page.getByText("The trained model is unavailable.", {exact:true})).toBeVisible();
  await expect(page.getByLabel("Mental fatigue", {exact:true})).toHaveValue("6.5");
});
