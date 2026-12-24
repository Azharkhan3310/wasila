# Project: Wasila
Hackathon: CodeStorm Karachi 2026, track "Khidmat - Community Welfare".
Submission deadline: 25 Dec 2026, 7:00 AM PKT. I aim to submit by 6:30 AM.

The code and README still use the old name "Khidmat". Rename only when I ask.

## About me
I am working alone, on Windows. I know Python.
Reply in simple Roman Urdu. Keep code and code comments short and clear.
Be honest and critical. Do not agree just to please me.

## What the app does
1. A person in need speaks or types their need in Urdu.
2. Gemini turns it into a case and reads any attached document.
3. An organisation verifies or rejects the case.
4. A donor gives a demo donation to a verified case, through the organisation.
5. The organisation reports the result.
Each role (needy, org, donor) has its own profile.

## Tech
Python, Streamlit, Gemini API, Firestore (SQLite as local fallback), Cloud Run.
- app.py: screens
- core.py: Gemini, matching, cases, donations
- store.py: database
- data/services.json: real organisations, each with a source link
Run: `python -m streamlit run app.py`
Keep Gemini as the AI inside the app. I am entering the Gemini API prize.

## Rules that must not break
- AI only advises. A human in the organisation verifies every case.
- Donors never see the needy person's name, phone or document.
- Donations are simulated and labelled as demo. No real payments.
- Never invent organisations, phone numbers or sources.
- Use fictional demo data only.

## How to work
- Fix bugs first. Make the smallest change that works.
- Do not add features unless I ask. Farmers and animal sellers are future plans only.
- Tell me how to test each change. Never say it works if it was not tested.
- Warn me if a request is too big for the time left.

## Git and secrets
- I commit and push myself. Never run git commit or git push.
- After a change, suggest a short commit message.
- Never ask for, open or print API keys or .streamlit/secrets.toml.
