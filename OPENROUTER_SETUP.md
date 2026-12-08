# OpenRouter hello test

New GPT experiments use the official OpenAI platform and the separate
`[openai]` section in `openai.local.config`. Keep the OpenRouter credential
under `[openrouter]` for Jev and OpenRouter-specific diagnostics. Existing
experiments record their planned provider in their manifests.

## Check remaining credits without inference

```powershell
.\baseline\BuildArena\.venv\Scripts\python.exe .\code\scripts\check_openrouter_credits.py
```

Reads the same saved key and uses GET /api/v1/key and GET /api/v1/credits only. Reports per-key usage/remaining allowance separately from account credits (total_credits minus total_usage). A null key limit means no configured key cap, not unlimited money. The account credits endpoint requires a management key according to current docs; with a normal key, HTTP 403 produces a clear partial report and dashboard link. Missing balances are reported as unavailable, never assumed zero. No model requests, purchases or automatic retries occur. [Credits API](https://openrouter.ai/docs/api/api-reference/credits/get-remaining-credits), [current-key API](https://openrouter.ai/docs/api/api-reference/api-keys/get-current-api-key).

The existing root `openai.local.config` file is Git-ignored and now supports a separate provider section:

```ini
[openrouter]
api_key = YOUR_OPENROUTER_KEY
```

Fill the existing blank line under this section locally. Do not add quotes, create a second section with the same name, or put the OpenRouter key under `[openai]`. An existing OPENROUTER_API_KEY environment variable overrides this file. The config is plaintext; keep it local. Only the blank `.example` is suitable for sharing.

In PowerShell:

```powershell
Set-Location 'C:\Users\dujw\Desktop\functional_correctness_project\research\research'
notepad .\openai.local.config
```

Save and close Notepad, then run:

```powershell
.\baseline\BuildArena\.venv\Scripts\python.exe .\code\scripts\test_openrouter_hello.py
```

The Python script sends one chat completion with a hello prompt to `https://openrouter.ai/api/v1`, defaults to `openrouter/free`, requests at most 128 output tokens, and disables SDK retries. It prints the selected model, response ID, visible greeting and token usage. No raw provider error or credential is printed. A free router can be capacity-limited or select a model that fails to return a visible greeting within the cap; errors or empty replies do not prove the key is invalid.

An optional `--model author/model-id` selects a specific OpenRouter model. A paid model incurs that model's charges. The free default tests the request path, not remaining paid credits or BuildArena tool compatibility. This change does not switch BuildArena's generation client to OpenRouter.

Official references: [OpenRouter quickstart](https://openrouter.ai/docs/quickstart), [free-model router](https://openrouter.ai/openrouter/free).
