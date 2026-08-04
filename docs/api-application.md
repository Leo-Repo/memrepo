# API Application Guide

MemRepo assumes you do not have an API credential yet. Start with the smallest credential that supports your use case, and keep every secret outside the repository.

## Route 1: Personal Token for Quick Validation

Use this route for your own experiment before building a formal app.

1. Open the MaiMemo/Markji official Open API documentation at <https://open.maimemo.com/>.
2. Get a personal request credential from the app path described by the official docs, or from the Open API token page if available in your account.
3. Store it as a private runtime variable named `MAIMEMO_TOKEN`.
4. Copy `.env.example` only if you need local testing, then keep the real file named `.env` and uncommitted.
5. Run only dry-run commands first:

```bash
python -m memrepo maimemo apply examples/actions.sample.json --dry-run
```

Never paste the token into README, skill files, issues, chat examples, git commits, logs, screenshots, or exported artifacts.

## Route 2: Formal Open Platform Application

Use this route when you want a real third-party application flow.

1. Log in to <https://open.maimemo.com/app>.
2. Create an application and read/accept the Open Platform service agreement.
3. Fill in application name, description, homepage URL, callback URL, and scopes.
4. Do not use a misleading official-looking name. Avoid names that imply it is an official MaiMemo, Markji, or platform-owned app.
5. Choose the application template:
   - Backend app: use OIDC Authorization Code. Keep `client_secret` only in server environment variables.
   - Pure frontend app: use OIDC PKCE. Do not store any `client_secret`.
6. Submit for review.
7. After approval, store `client_id`, issuer, callback URL, and scopes in a private config or platform private variables.

The issuer documented by the platform is:

```text
https://accounts.maimemo.com/oidc
```

Request only the minimum scopes needed for the current feature. If a token expires or returns 401/403, reauthorize instead of logging the old token.

### Verified OIDC Operational Notes (2026-08)

These notes were confirmed against the live MaiMemo OIDC issuer.

**Issuer endpoints (from `/.well-known/openid-configuration`):**

```text
authorization_endpoint: https://accounts.maimemo.com/oidc/auth
token_endpoint:         https://accounts.maimemo.com/oidc/token
userinfo_endpoint:      https://accounts.maimemo.com/oidc/me
```

**Scopes for Markji card access** (as listed on the open platform "业务授权范围"):

```text
open.memo.content:read   墨墨背单词内容读取
open.memo.content        墨墨背单词内容读写
open.memo.study:read     墨墨背单词学习记录读取
open.memo.study          墨墨背单词学习记录读写
open.markji.content:read 墨墨记忆卡内容读取
open.markji.content      墨墨记忆卡内容读写
offline_access           离线访问
```

Recommended request scope for MemRepo (read/write cards + offline refresh):

```text
openid profile open.markji.content offline_access
```

**Known pitfalls (all hit in production):**

1. **`prompt=consent` is REQUIRED to obtain a refresh_token.** Without it the
   server silently drops `offline_access` and the token response contains no
   `refresh_token`. The platform documents this on the permission page.
2. **`product` is NOT a valid scope** for Markji data access; requesting it
   returns `error=invalid_scope`. Use `open.markji.content`.
3. **The server rotates `refresh_token` on every refresh** — always persist the
   newly returned refresh_token or the next refresh will fail with
   `invalid_grant`.
4. **A refresh request must echo the originally granted scope**, otherwise the
   server returns `error=invalid_scope, "refresh token missing requested scope"`.
5. **GitHub Pages / static hosts work fine as a callback target** — the browser
   redirects to `https://your-domain/?code=...`, the static page 404s, and the
   `code` value can be copied from the address bar and exchanged manually.
6. **Deck / chapter / card IDs are bound to the authorization context.** The
   same MaiMemo account sees different `mkjd_*` / `mkjch_*` / `mkjc_*` IDs
   depending on the credential used (legacy personal token vs OIDC access
   token). IDs cached from an old token will fail with
   `common_invalid_res_id` (HTTP 400) once you switch auth routes. Always
   re-query deck/chapter IDs with the token you are about to use — never
   hardcode IDs from a different authorization context.
7. `access_token` has a 24h lifetime (`expires_in: 86400`); `offline_access`
   refresh keeps it alive indefinitely.

**MemRepo CLI integration** (after approval, with `MAIMEMO_CLIENT_ID` /
`MAIMEMO_CLIENT_SECRET` / `MAIMEMO_REDIRECT_URI` configured):

```bash
python -m memrepo maimemo oidc-auth-url          # print authorization URL (prompt=consent included)
python -m memrepo maimemo oidc-exchange CODE     # exchange code -> save tokens (~/.hermes/maimemo_tokens.json)
python -m memrepo maimemo oidc-refresh           # force refresh (also used automatically when near expiry)
python -m memrepo maimemo oidc-status            # show token health
python -m memrepo maimemo list-decks             # normal API calls now use the OIDC token automatically
```

`resolve_access_token()` (in `src/memrepo/oidc.py`) is used by all Markji API
calls: it returns a valid token, refreshes automatically near expiry, and falls
back to the legacy `MAIMEMO_TOKEN` env var when no OIDC tokens are stored.

### Homepage URL and Callback URL

For a formal OAuth/OIDC application, you need at least one reachable HTTPS web page. The platform documentation says the homepage must be an online HTTPS page and should use the same domain as the login callback URL.

Recommended production values for MemRepo:

```text
Homepage URL: https://memrepo.example.com
Callback URL: https://memrepo.example.com/auth/maimemo/callback
```

Recommended backend routes:

```text
GET  /                         public app homepage and privacy/support notes
GET  /auth/maimemo/login       redirects the user to MaiMemo OIDC
GET  /auth/maimemo/callback    receives code/state and exchanges tokens
POST /agent/maimemo/actions    private Agent/Gateway endpoint for card operations
POST /agent/feishu/sync        private Agent/Gateway endpoint for Feishu sync
```

You need a server if you choose a backend app, because the server must receive the callback and protect `client_secret`. This is the recommended MemRepo path.

You do not need a backend server only if you choose a pure frontend app with PKCE, but you still need a deployed HTTPS page for the callback. A pure frontend app is less suitable for MemRepo Gateway because it cannot safely hold server-side secrets and is awkward for Feishu/token sync jobs.

For local development, use a temporary HTTPS tunnel only for testing the callback, such as a Cloudflare Tunnel or a similar tool. Do not publish local callback URLs as production settings.

### MemRepo Gateway Flow

For the `MaiMemo OAuth app + MemRepo Gateway + Skill/Doubao Agent + Feishu API` architecture:

1. The user opens `https://memrepo.example.com/auth/maimemo/login`.
2. MaiMemo asks the user to authorize the app.
3. MaiMemo redirects to `https://memrepo.example.com/auth/maimemo/callback`.
4. MemRepo Gateway exchanges the authorization code for tokens.
5. The Gateway stores tokens securely on the server side, or stores only an encrypted refresh/session reference.
6. Doubao/Agent never sees `client_secret` or raw long-lived tokens.
7. Doubao/Agent calls MemRepo Gateway actions, such as "create Markji card", "list decks", or "sync recognized cards to Feishu".
8. Gateway calls MaiMemo OpenAPI and Feishu OpenAPI, applies privacy checks, and returns a safe summary to the Agent.

In this architecture, the Open Platform application is the place where MaiMemo users authorize your external app to access MaiMemo data. Feishu does not directly query MaiMemo. Feishu integration still requires MemRepo Gateway or another service to read MaiMemo data and write/sync the selected output into Feishu.

Minimum server-side private configuration:

```env
MAIMEMO_OIDC_ISSUER=https://accounts.maimemo.com/oidc
MAIMEMO_CLIENT_ID=replace-after-approval
MAIMEMO_CLIENT_SECRET=replace-after-approval
MAIMEMO_REDIRECT_URI=https://memrepo.example.com/auth/maimemo/callback
MAIMEMO_SCOPES=openid profile replace-with-approved-markji-scopes
FEISHU_APP_ID=replace-with-private-value
FEISHU_APP_SECRET=replace-with-private-value
```

Do not put these values in public skill files, Doubao prompts, README examples, or git commits.

## Feishu Knowledge Base Credentials

For Feishu, configure only public or explicitly authorized knowledge spaces.

- Store tokens in `FEISHU_ACCESS_TOKEN` or a platform secret manager.
- For long-running local tests, prefer `FEISHU_APP_ID` + `FEISHU_APP_SECRET`; MemRepo can exchange them for a fresh `tenant_access_token`.
- Store allowed spaces in `FEISHU_SPACE_ALLOWLIST` as a comma-separated list of Feishu wiki `space_id` values.
- Do not commit real Feishu document, wiki, or base URLs from private spaces.
- When exporting source traces, prefer title plus a local hash instead of owner, creator, or account fields.

Example:

```env
FEISHU_SPACE_ALLOWLIST=space-id-1,space-id-2,space-id-3
```

For richer per-space rules, put the list in `memrepo.private.yaml`:

```yaml
feishu:
  allowlist:
    - space_id: "space-id-1"
      root_node_token: "node-token-1"
      allowed_operations:
        - read
        - create_document
        - create_space
      dangerous_operations:
        delete_document: disabled-by-default
        delete_space: disabled-by-default
```

Creating new Feishu knowledge spaces or documents is allowed when the user explicitly asks for it. Deleting spaces or documents is dangerous and must stay disabled by default: require a preview, exact IDs, and an explicit confirmation phrase before any delete operation.

## Before Any API Write

1. Generate card JSON.
2. Validate it with `python -m memrepo cards validate`.
3. Run `python -m memrepo privacy scan --release`.
4. Generate action preview with `python -m memrepo maimemo apply ... --dry-run`.
5. Execute only when the action contains `confirm_apply=true` and the user has confirmed the preview.
