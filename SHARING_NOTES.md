# Sharing Notes

Before another person uses this project:

1. Copy `.env_example` to `.env`.
2. Fill in their own `OPENAI_API_KEY` or `GOOGLE_API_KEY`.
3. Choose `AI_PROVIDER=openai` or `AI_PROVIDER=gemini`.
4. Run `python3 run.py --mode check` first.

Known status as of 2026-03-31:

- GUI startup check passes.
- Database loads correctly.
- Gemini requests currently depend on the user's own quota and billing.
- Playwright crawler is not currently usable on this machine because Chromium crashes on launch.

Do not share real API keys inside this folder.
