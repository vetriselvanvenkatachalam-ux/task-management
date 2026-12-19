# Security Design
- Argon2id/bcrypt password hashing; never store plaintext passwords.
- Short-lived access tokens; hashed, rotated and revocable refresh tokens.
- RBAC plus project-level object authorization on every endpoint.
- Validate assignee/project membership server-side.
- Restrict CORS; Redis-backed login rate limits.
- TLS in deployment; secrets via environment/secret manager.
- Least-privilege DB users; private network exposure.
- Never log credentials, tokens or sensitive payloads.

## Authentication implementation status
- Passwords are hashed using Argon2 via pwdlib; plaintext passwords are never stored or returned.
- Access tokens are JWTs signed with HS256 using the local SECRET_KEY; tokens carry sub, iat, exp, and type=access.
- Protected API routes require Authorization: Bearer <token>.
- Login returns a generic invalid-credentials response to avoid account enumeration.
- The .env file contains local secrets and must never be committed.
- Before production: move secrets to a secret manager, use TLS, implement refresh-token rotation/revocation, rate-limit login/register, add password reset and email verification, and review token lifetime/algorithm policy.
