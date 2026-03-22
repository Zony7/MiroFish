# MimoRoot Startup Guide

This guide is for the graph-first fault-diagnosis flow, not the original social-simulation flow.

## 1. Clone the repository

```bash
git clone <your-fork-url>
cd MiroFish
```

## 2. Prepare `.env`

```bash
cp .env.example .env
```

Fill these values in `.env`:

- `LLM_API_KEY`
- `LLM_BASE_URL`
- `LLM_MODEL_NAME`
- `ZEP_API_KEY`

If you use Bailian:

```env
LLM_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
LLM_MODEL_NAME=qwen-plus
```

## 3. Bootstrap the project

```bash
bash ./scripts/bootstrap-mimoroot.sh
```

This does three things:

1. Creates `backend/.venv`
2. Installs `backend/requirements-mimoroot.txt`
3. Installs frontend dependencies

## 4. Start the backend

```bash
bash ./scripts/start-backend.sh
```

Backend default address:

- `http://127.0.0.1:5001`

## 5. Start the frontend

In another terminal:

```bash
bash ./scripts/start-frontend.sh
```

Frontend default address:

- `http://localhost:3000`

## 6. Open the product

- Home: `http://localhost:3000/`
- Process: `http://localhost:3000/process/<project_id>`
- Diagnosis workbench: `http://localhost:3000/diagnosis`

## Runtime Data

Code and sample dossiers can be pushed to GitHub.

These local runtime files are not committed by default:

- `.env`
- `backend/uploads`

That means a fresh machine can run the product, but it will not automatically inherit your old local projects and diagnosis artifacts.

If you want to migrate your existing runtime data too, copy:

```bash
backend/uploads
.env
```

## Notes

- Use `backend/requirements-mimoroot.txt` for the fault-diagnosis product flow.
- The original `backend/requirements.txt` still contains OASIS dependencies for the old simulation flow.
- If your network environment injects proxy variables and Zep/Bailian calls fail, temporarily unset `HTTP_PROXY`, `HTTPS_PROXY`, and `ALL_PROXY` before starting the backend.
