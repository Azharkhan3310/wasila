# Wasila 🤝

**Speak your need in Urdu. A welfare organisation verifies it. Donors fund verified cases through that organisation.**

Built for CodeStorm Karachi 2026, track: *Khidmat - Community Welfare*.

**Live demo:** https://wasila-394920616225.asia-south1.run.app

## Problem
Donors often can't tell whether a request for help is genuine, and people in need struggle to present their case. Wasila puts a welfare organisation in between.

## Flow
1. **Person in need** speaks or types in Urdu, Roman Urdu or English. Gemini turns it into a structured case.
2. They may attach a document photo. Gemini lists what it shows and what a human should check.
3. **Organisation** verifies or rejects the case. AI never makes this decision.
4. **Donor** funds a verified case. The donation is recorded to the organisation, not the individual.
5. The organisation reports the result, which the donor and the person in need can see.

Each role has its own profile. Donors never see the name, phone or document of the person in need.

## Google technology
| Service | Use |
|---|---|
| Gemini API | Urdu audio understanding, structured triage, document reading |
| Cloud Firestore | Users, cases and donations |
| Cloud Run | Hosting (Dockerfile included) |
| Google Maps links | Finding nearby services |

## Run
```bash
pip install -r requirements.txt
mkdir .streamlit
cp secrets.example.toml .streamlit/secrets.toml   # Windows: copy secrets.example.toml .streamlit\secrets.toml
python -m streamlit run app.py
```
Without the `[firebase]` section the app uses local SQLite. On Cloud Run set `USE_FIRESTORE=1` and `GEMINI_API_KEY`.

## Limits
- Prototype: accounts have no password and donations are simulated. Use fictional data only.
- Demo organisations are fictional. The nearby-services list comes from public web pages and must be confirmed before visiting.

## Next
Real login, a licensed payment partner, and in-kind giving: donors buy rations or animals from local farmers, delivered through the organisation.

## Built with
Python and Streamlit. AI coding tools were used during development.

