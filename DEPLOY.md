# Deploying SmartHire for **free** (no credit card)

This deploys the whole app on free tiers that require **only an email or
GitHub login** — no payment method:

| Piece          | Host                  | Free? | Card? |
| -------------- | --------------------- | ----- | ----- |
| Frontend (SPA) | **Vercel**            | ✅    | ❌ No |
| Backend (API)  | **Render** web svc    | ✅    | ❌ No |
| Database       | **Render** Postgres¹  | ✅    | ❌ No |
| AI             | FAKE_MODE (built-in)  | ✅    | ❌ No |
| Email          | console (logs)        | ✅    | ❌ No |

¹ Render's free Postgres is deleted ~30 days after creation. For a **permanent**
free DB, use **Neon** or **Supabase** (both free, both support `pgvector`) — see
[Option B](#db-option-b-neon-permanent-free).

> **Do I need any mail?** Only to *sign up* for Vercel/Render (or just log in
> with GitHub). The app itself sends no real email — notifications print to the
> server logs via the console backend.

---

## 0. One-time: put the project on GitHub

The project currently isn't its own Git repo (the Git root is your home
folder). Make it a standalone repo and push it — **this is the one step only
you can do** (it uses your GitHub login):

```bash
cd ~/Desktop/aiResume
git init                       # already done for you if a .git/ exists here
git add .
git commit -m "SmartHire: initial deployable commit"

# Create an EMPTY repo on github.com first (no README), then:
git branch -M main
git remote add origin https://github.com/<you>/smarthire.git
git push -u origin main
```

Everything below reads from that repo.

---

## 1. Backend + DB on Render (Blueprint = one click)

A [`render.yaml`](./render.yaml) is included, so Render provisions everything.

1. Go to **render.com → New → Blueprint**.
2. Connect your GitHub and pick the `smarthire` repo.
3. Render reads `render.yaml` and creates:
   - **smarthire-api** (web service, free) — Django + Gunicorn
   - **smarthire-db** (Postgres 16, free, with `pgvector`)
4. Click **Apply**. First build takes a few minutes.

What the blueprint does automatically:
- Installs `backend/requirements/free.txt` (slim — no torch/spaCy, so it fits).
- `collectstatic` (served by WhiteNoise).
- Enables `pgvector`, runs `migrate`, and builds offline embeddings
  (`backfill_embeddings`) — all in `scripts/render_release.sh`.
- Generates `DJANGO_SECRET_KEY` and `JWT_SIGNING_KEY` for you.
- Runs the API with settings `config.settings.free`.

When it's live you'll get a URL like **`https://smarthire-api.onrender.com`**.
Check `https://smarthire-api.onrender.com/health/` → should return OK.

> ⏱️ **Cold starts:** free web services sleep after ~15 min idle; the next
> request takes 30–60 s to wake. Perfect for demos/portfolios.

### Create the first admin user (optional)
Render Dashboard → smarthire-api → **Shell**:
```bash
python manage.py createsuperuser
```

---

## 2. Frontend on Vercel

1. Go to **vercel.com → Add New → Project**, import the same repo.
2. **Root Directory:** set to `frontend`.
3. Framework preset auto-detects **Vite** (a [`vercel.json`](./frontend/vercel.json)
   is included for SPA routing).
4. Add an **Environment Variable** (Production):
   - `VITE_API_URL = https://smarthire-api.onrender.com`  *(your Render URL, no trailing slash)*
5. **Deploy.** You'll get a URL like **`https://smarthire.vercel.app`**.

`free.py` already trusts `*.vercel.app` for CORS/CSRF, so it works immediately.
To lock it down to your exact URL, set these on the Render service and redeploy:
```
CORS_ALLOWED_ORIGINS = https://smarthire.vercel.app
CSRF_TRUSTED_ORIGINS = https://smarthire.vercel.app
DJANGO_ALLOWED_HOSTS = smarthire-api.onrender.com
```

That's it — open the Vercel URL and sign up. 🎉

---

## DB Option B: Neon (permanent free)

If you'd rather not lose the DB after 30 days:

1. **neon.tech → New Project** (free, no card). Copy the connection string.
2. In `render.yaml`, **delete** the entire `databases:` block.
3. On the Render service, set `DATABASE_URL` to the Neon string (ensure it ends
   with `?sslmode=require`).
4. Neon supports `pgvector`; the release script runs `CREATE EXTENSION vector`
   for you.

(Supabase works the same way — Project → Settings → Database → Connection string.)

---

## Persisting uploaded files (avatars/résumés)

Free hosts have **ephemeral disk** — uploads vanish on redeploy/restart. The app
works fine without object storage (Django serves `/media/` directly), but for
**permanent** uploads use **Cloudflare R2** (free 10 GB, S3-compatible):

Set on the Render service:
```
USE_S3=true
AWS_ACCESS_KEY_ID=...
AWS_SECRET_ACCESS_KEY=...
AWS_STORAGE_BUCKET_NAME=smarthire
AWS_S3_ENDPOINT_URL=https://<account>.r2.cloudflarestorage.com
AWS_S3_REGION_NAME=auto
```
`get_photo_url` then returns absolute S3 URLs automatically.

---

## What's free vs. degraded on this tier

| Feature | Status on free tier |
| --- | --- |
| Auth, jobs, applications, profiles, dashboards | ✅ Full |
| AI feedback / cover letters / chatbot | ✅ FAKE_MODE (deterministic, offline) |
| Semantic matching | ✅ Offline hash embeddings (`backfill_embeddings`) |
| Résumé **PDF parsing** (spaCy NER) | ⚠️ Needs ML extras — not installed on free tier |
| Real Gemini output | ➕ Add `GEMINI_API_KEY` (Google AI Studio has a free quota) |
| Background jobs (Celery) | ⚠️ Run eagerly/synchronously (no worker dyno) |
| Email | 📝 Printed to server logs (no SMTP) |

Nothing here costs money. To enable real AI later, paste a free **Gemini API
key** from Google AI Studio into `GEMINI_API_KEY` on Render.
