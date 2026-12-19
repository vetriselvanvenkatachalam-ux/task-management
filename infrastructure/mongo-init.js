// Executed by the official MongoDB image during first-time database creation.
// The application connects as this least-privilege user, not as root.
const appUsername = process.env.MONGO_APP_USERNAME;
const appPassword = process.env.MONGO_APP_PASSWORD;

if (!appUsername || !appPassword) {
  throw new Error('MONGO_APP_USERNAME and MONGO_APP_PASSWORD are required');
}

db.createUser({
  user: appUsername,
  pwd: appPassword,
  roles: [{ role: 'readWrite', db: 'task_management' }],
});
