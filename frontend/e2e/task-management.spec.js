import { test, expect } from '@playwright/test';

test('user can register, manage a project and task, collaborate, move a task, and sign in again', async ({ page }) => {
  test.setTimeout(90_000);
  const unique = `${Date.now()}`;
  const email = `e2e-${unique}@example.com`;
  const password = 'TaskFlow-E2E-2026!';
  const projectName = `E2E Project ${unique}`;
  const taskName = `E2E Task ${unique}`;
  const comment = `E2E comment ${unique}`;
  const editedComment = `Edited E2E comment ${unique}`;
  const label = `E2E Label ${unique}`;
  const editedLabel = `Edited E2E Label ${unique}`;

  const memberEmail = `e2e-member-${unique}@example.com`;

  await page.goto('/register');
  await page.getByLabel('Full name').fill('TaskFlow E2E User');
  await page.getByLabel('Email address').fill(email);
  await page.getByLabel('Password').fill(password);
  await page.getByRole('button', { name: 'Create account' }).click();
  await expect(page.getByRole('heading', { name: 'Task Management' })).toBeVisible();
  await expect(page.getByText('Welcome, TaskFlow E2E User')).toBeVisible();

  await page.getByRole('button', { name: /New project/i }).click();
  await page.getByLabel('Project name').fill(projectName);
  await page.getByLabel('Description').fill('Created by the Playwright end-to-end test.');
  await page.getByRole('button', { name: 'Create project' }).click();
  await expect(page.getByText(projectName)).toBeVisible();

  await page.getByRole('button', { name: /New task/i }).click();
  await page.getByLabel('Title').fill(taskName);
  await page.getByLabel('Description').fill('Validate the complete TaskFlow workflow.');
  await page.getByLabel('Priority').selectOption('HIGH');
  await page.getByRole('button', { name: 'Save task' }).click();
  const taskCard = page.locator('.task-card').filter({ hasText: taskName });
  await expect(taskCard).toBeVisible();

  await taskCard.click();
  await page.getByPlaceholder('Write a comment…').fill(comment);
  await page.getByRole('button', { name: 'Add comment' }).click();
  const commentCard = page.locator('.comment-item').filter({ hasText: comment });
  await expect(commentCard).toBeVisible();
  await commentCard.getByRole('button', { name: 'Edit' }).click();
  await page.locator('.comment-edit-form textarea').fill(editedComment);
  await page.getByRole('button', { name: 'Save comment' }).click();
  const editedCommentCard = page.locator('.comment-item').filter({ hasText: editedComment });
  await expect(editedCommentCard).toBeVisible();
  page.once('dialog', dialog => dialog.accept());
  await editedCommentCard.getByRole('button', { name: 'Delete' }).click();
  await expect(page.locator('.comment-item').filter({ hasText: editedComment })).toHaveCount(0);

  await page.getByPlaceholder('New label name').fill(label);
  await page.getByRole('button', { name: 'Create label' }).click();
  const labelRow = page.locator('.project-label-row').filter({ hasText: label });
  await expect(labelRow).toBeVisible();
  await labelRow.getByRole('button', { name: 'Attach' }).click();
  await expect(labelRow.getByRole('button', { name: 'Detach' })).toBeVisible();
  await labelRow.getByRole('button', { name: 'Detach' }).click();
  await expect(labelRow.getByRole('button', { name: 'Attach' })).toBeVisible();
  await labelRow.getByRole('button', { name: 'Attach' }).click();
  await labelRow.getByRole('button', { name: 'Edit' }).click();
  await page.getByLabel('Edit label name').fill(editedLabel);
  await page.getByRole('button', { name: 'Save label' }).click();
  const editedLabelRow = page.locator('.project-label-row').filter({ hasText: editedLabel });
  await expect(editedLabelRow).toBeVisible();
  page.once('dialog', dialog => dialog.accept());
  await editedLabelRow.getByRole('button', { name: 'Delete' }).click();
  await expect(editedLabelRow).toHaveCount(0);
  await page.getByRole('button', { name: '×' }).last().click();

  const memberRegistration = await page.request.post('http://localhost:8000/api/v1/auth/register', {
    data: { full_name: 'TaskFlow E2E Member', email: memberEmail, password },
  });
  expect(memberRegistration.status()).toBe(201);
  await page.getByRole('button', { name: 'Members' }).click();
  await page.getByLabel('Email address').fill(memberEmail);
  await page.getByLabel('Project role').selectOption('PROJECT_MANAGER');
  await page.getByRole('button', { name: 'Add member' }).click();
  await expect(page.getByText('TaskFlow E2E Member')).toBeVisible();
  await expect(page.getByLabel(`Role for ${memberEmail}`)).toHaveValue('PROJECT_MANAGER');
  page.once('dialog', dialog => dialog.accept());
  await page.getByRole('button', { name: 'Remove' }).click();
  await expect(page.getByText('TaskFlow E2E Member')).toHaveCount(0);
  await page.getByRole('button', { name: '×' }).last().click();

  const inProgressColumn = page.locator('.column').nth(1);
  await taskCard.dragTo(inProgressColumn);
  await expect(inProgressColumn.locator('.task-card').filter({ hasText: taskName })).toBeVisible();

  await page.getByRole('button', { name: 'Sign out' }).click();
  await expect(page).toHaveURL(/\/login$/);
  await page.getByLabel('Email address').fill(email);
  await page.getByLabel('Password').fill(password);
  await page.getByRole('button', { name: 'Sign in' }).click();
  await expect(page.getByRole('heading', { name: 'Task Management' })).toBeVisible();
  await expect(page.locator('.column').nth(1).getByText(taskName)).toBeVisible();

  const projectCard = page.locator('.project-card').filter({ hasText: projectName });
  await projectCard.getByRole('button', { name: 'Edit' }).click();
  await page.getByLabel('Project name').last().fill(`${projectName} Updated`);
  await page.getByRole('button', { name: 'Save project' }).click();
  const updatedProjectCard = page.locator('.project-card').filter({ hasText: `${projectName} Updated` });
  await expect(updatedProjectCard).toBeVisible();
  await updatedProjectCard.getByRole('button', { name: 'Archive' }).click();
  await expect(updatedProjectCard.getByText('ARCHIVED')).toBeVisible();
  await updatedProjectCard.getByRole('button', { name: 'Restore' }).click();
  await expect(updatedProjectCard.getByRole('button', { name: 'Archive' })).toBeVisible();
  page.once('dialog', dialog => dialog.accept());
  await updatedProjectCard.getByRole('button', { name: 'Delete' }).click();
  await expect(page.locator('.project-card').filter({ hasText: `${projectName} Updated` })).toHaveCount(0);
});


test('protected dashboard redirects signed-out users and invalid login displays a useful error', async ({ page }) => {
  await page.goto('/');
  await expect(page).toHaveURL(/\/login$/);
  await page.getByLabel('Email address').fill('missing-user@example.com');
  await page.getByLabel('Password').fill('Wrong-Password-123!');
  await page.getByRole('button', { name: 'Sign in' }).click();
  await expect(page.getByRole('alert')).toContainText('Incorrect email or password');
});
