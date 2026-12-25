# Wasila 🤝

**Speak your need in Urdu. A welfare organisation verifies it. Donors fund verified cases through that organisation.**

Built for CodeStorm Karachi 2026, track: *Khidmat - Community Welfare*.

**Live demo:** https://wasila-5izpatjgewuxntk78ie2vg.streamlit.app/

**Old live demo (Cloud Run, currently offline):** https://wasila-394920616225.asia-south1.run.app

Originally deployed on Cloud Run with Firestore. The event billing account was closed on the morning of 25 Dec, so this demo runs on Streamlit Community Cloud with SQLite.

## Problem
With paper forms, welfare teams can't easily see who has already been helped. Donors often can't tell whether a request for help is genuine, and people in need struggle to present their case. Wasila puts a welfare organisation in between.

## Flow
1. **Person in need** speaks or types in Urdu, Roman Urdu or English. Gemini turns it into a structured case.
2. They may attach a document photo. Gemini lists what it shows and what a human should check.
3. **Organisation** verifies or rejects the case. AI never makes this decision.
4. **Donor** funds a verified case. The donation is recorded to the organisation, not the individual.
5. The organisation reports the result, which the donor and the person in need can see.

## Track requirements
| Requirement | In Wasila |
|---|---|
| Take requests for food, rations or medical help | Urdu voice, text or a paper form |
| Flag possible duplicates for a person to check | Compares account, phone, name with area, and wording. Shows the reason; staff decide |
| Estimate meals per location for tomorrow | Average of the last 7 daily counts, plus open food requests, plus a buffer staff can change |
| Bonus: photo of a paper form into a record | Gemini fills the record; staff check it before saving |

Each role has its own profile. Donors never see the name, phone or document of the person in need.

## Google technology
| Service | Use |
|---|---|
| Gemini API | Urdu audio understanding, structured triage, document reading, paper forms into records |
| Cloud Firestore | Users, cases, donations and daily meal counts |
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
- The meal estimate is a simple average, not a trained forecast. The demo history is made up.
- Duplicate matching is rule-based and can miss or over-flag.
- Demo organisations are fictional. The nearby-services list comes from public web pages and must be confirmed before visiting.

## Next
Real login, a licensed payment partner, and in-kind giving: donors buy rations or animals from local farmers, delivered through the organisation.

## Built with
Python and Streamlit. AI coding tools were used during development.

