# No-cost hosted judge demo

This deployment recipe uses Railway's Free plan with a single service replica and one persistent volume. The app uses SQLite and an in-process background worker, so do not add replicas or share its SQLite file across services. Railway's Free plan includes a limited monthly usage credit; deployment can sleep, and the app may be suspended if usage exceeds included limits. Do not upgrade or enable paid usage for this submission.

Railway's current documentation says its Free plan supports one 0.5 GB volume and one service replica. Persistent volume usage is billed against the account's included usage. Monitor the Railway usage page and stop the service if included credits run low. This is a judge/demo host, not a production availability promise.

## What this deployment protects

- `AUTH_REQUIRED=true` is set in the provided Docker image; the service fails startup if its password or session-signing secret is missing or too short.
- All pages, static assets, API endpoints, and interactive API docs require the shared password. `/health` is the only public operational endpoint.
- Sessions use a signed, HTTP-only, `SameSite=Strict`, secure cookie with a 12-hour lifetime. The shared password and signing secret belong in Railway's private service variables only.
- Startup profiles, research runs, evidence, decisions, and drafts share one workspace behind that password. Do not enter confidential or personal information. Individual accounts and per-user data separation are not implemented.
- `Dockerfile` uses `/data/signalscout.db`; attach the persistent Railway volume at `/data`. Without the volume, SQLite data is temporary.
- Use exactly one replica. In-process research work will not survive service restarts or redeploys.

## Prepare the service

1. Push the public repository to GitHub. Connect `NexVixTh/Signal-Scout` to a new Railway service and let Railway build the repository's `Dockerfile`.
2. Select the Free plan. Attach one volume mounted at `/data` and keep the service to one replica.
3. Generate a Railway public domain in the service's Networking settings. The free Railway domain is the demo URL; do not add paid custom domains or upgrade the plan.
4. Add these variables in the Railway service's **Variables** page. Never commit their values:

   | Variable | Value |
   | --- | --- |
   | `AUTH_REQUIRED` | `true` |
   | `APP_PASSWORD` | A unique password with at least 16 characters; keep it private and share it with judges only through an appropriate private channel |
   | `APP_SESSION_SECRET` | A fresh random string of at least 32 characters |
   | `SESSION_COOKIE_SECURE` | `true` |
   | `DATABASE_URL` | `sqlite:////data/signalscout.db` |
   | `TAVILY_API_KEY` | A key from the provider's free tier |
   | `EXTRACTION_PROVIDER_ORDER` | `gemini,groq,openrouter` |
   | `GEMINI_API_KEY` / `GROQ_API_KEY` / `OPENROUTER_API_KEY` | Optional keys created under free access only; leave blank if not used |

5. Do not configure `OLLAMA_HOST=localhost` in Railway. Ollama runs on the developer's computer, not inside this service. If no hosted provider key is set, extraction will have no available model.
6. Confirm the deployment is healthy at `/health`, then open the Railway URL. Sign in with the shared password and run the complete workflow using public, non-confidential information.
7. Test restart persistence by creating a non-sensitive test profile, restarting the service, and confirming the profile remains. Remove test data before inviting judges.
8. Recheck the spend/usage dashboard during the event. If the free allowance is exhausted, stop or suspend the service; do not switch to paid hosting or paid model plans.

Generate secrets locally in PowerShell; do not paste them into chat or source control:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

Run this separately for `APP_PASSWORD` and `APP_SESSION_SECRET`, and store the results only as Railway variables. Set `APP_PASSWORD` to at least 16 characters.

## Current limitation

Railway deployment is not completed automatically from this repository: it requires the owner to sign in, connect their hosting account, and add provider keys privately. The app has no per-user workspaces; the single password grants access to the shared demo workspace.

## Official host references

- [Railway Free plan and usage credits](https://railway.com/pricing)
- [Railway volumes and free-plan limits](https://docs.railway.com/reference/volumes)
- [Railway Docker deployments](https://docs.railway.com/guides/dockerfiles)
- [Railway health checks](https://docs.railway.com/deployments/healthchecks)
