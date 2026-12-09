# TRIAGEN — Mobile-first AI Event Planner

## What is included
- Responsive mobile-first event planner interface.
- Three-agent workflow: Mastermind, Workhorse, Devil's Advocate.
- Devil's Advocate reviews the plan and can trigger one correction pass.
- Schedule, budget split, checklist, risk report and print-to-PDF.
- Demo mode works without an API key.
- Optional real AI mode through an OpenAI API key stored on the server.

## Run locally
1. Install Python 3.10+.
2. Open this folder in a terminal.
3. Create a virtual environment (optional but recommended).
4. Install dependencies:
   `pip install -r requirements.txt`
5. Run:
   `python app.py`
6. Open `http://127.0.0.1:5000` on your computer.
   For phone testing on the same Wi-Fi, open `http://YOUR_COMPUTER_LAN_IP:5000`.

## Enable real AI agents
1. Copy `.env.example` to `.env`.
2. Add your API key to `OPENAI_API_KEY`.
3. Keep `.env` private; never put the API key in frontend JavaScript or publish it to GitHub.
4. Restart the server.

Without a key, the app runs in demo mode with rule-based sample planning. Real AI mode requires a valid API key and may incur API charges.

## Deploy
Deploy the folder to a Python-compatible host such as Render. Set the start command to:
`gunicorn app:app`
Add `OPENAI_API_KEY` and (optionally) `OPENAI_MODEL` as environment variables in the hosting dashboard. Do not commit `.env`.

## Important
Budget values are planning estimates, not supplier quotations. Verify venue capacity, accessibility, permissions, emergency arrangements, vendor prices and local rules before booking.