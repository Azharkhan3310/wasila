import base64
import os
from urllib.parse import quote_plus

import streamlit as st

import core
from store import FirestoreStore, SqliteStore, new_id

st.set_page_config(page_title="Wasila",page_icon="🤝", layout="centered")

ROLES = {"needy": "🙋 Zaroorat mand", "org": "🏢 Idara", "donor": "💚 Donor"}
ORG_FOR = {"medical": "org-umeed", "blood": "org-umeed", "emergency": "org-umeed",
           "food": "org-roshni", "education": "org-roshni"}
URGENCY = {"high":"🔴 Fori", "medium": "🟠 Darmiyana", "low": "🟢 Aam"}
STATUS = {"pending": "⏳ Idara check kar raha hai", "verified": "✅ Verified", "rejected": "❌ Manzoor nahi hua", "completed": "🎉 Madad pohanch gayi"}


def secret(name, default=""):
    try:
        return st.secrets[name]
    except (KeyError, FileNotFoundError):
        return os.environ.get(name, default)


@st.cache_resource
def get_store():
    account = secret("firebase", None)
    if account:
        store = FirestoreStore(dict(account))
    elif secret("USE_FIRESTORE"):
        store = FirestoreStore()
    else:
        store = SqliteStore()
    core.seed(store)
    return store


store = get_store()
API_KEY = secret("GEMINI_API_KEY")
user = store.get("users", st.session_state["user_id"]) if "user_id" in st.session_state else None


def rupees(amount):
    return f"Rs {amount:,}"


def newest(rows):
    return sorted(rows, key=lambda r: r["created"], reverse=True)


def names():
    return {u["id"]: u["name"] for u in store.all("users")}


def case_header(case):
    st.markdown(f"**#{case['id']} · {case['category'].title()} · {URGENCY[case['urgency']]}**")
    st.caption(f"{case['area'] or 'Ilaqa nahi bataya'} · {STATUS[case['status']]}")
    st.text(case["public_summary"])


def progress(case, donations):
    got = core.raised(donations, case["id"])
    st.progress(min(got / case["target"], 1.0), f"{rupees(got)} / {rupees(case['target'])}")
    return case["target"] - got


# ---------- Login ----------

def login_page():
    st.title("🤝 Wasila")
    st.write("Zaroorat se madad tak, bharose ke saath")
    st.info("Yeh demo hai. Asli CNIC, phone ya medical kaghzaat na dalein.")
    role = st.radio("Aap kaun hain?", list(ROLES), format_func=ROLES.get, horizontal=True)
    people = {u["id"]: u["name"] for u in store.all("users") if u["role"] == role and not u.get("walk_in")}
    chosen = st.selectbox("Account", list(people), format_func=people.get)
    if st.button("Dakhil hon", type="primary", use_container_width=True):
        st.session_state.user_id = chosen
        st.rerun()
    if role == "org":
        st.caption("Naya idara sirf Wasila ki team jor sakti hai, taake koi farzi idara na bana le.")
        return
    with st.expander("Naya account banayein"), st.form("signup"):
        name = st.text_input("Naam")
        area = st.text_input("Ilaqa")
        if st.form_submit_button("Account banayein"):
            if name.strip():
                st.session_state.user_id = store.put("users", new_id(), {
                    "role": role, "name": name.strip(), "area": area.strip(), "phone": "", "about": ""})
                st.rerun()
            st.warning("Naam zaroori hai.")


# ---------- Zaroorat mand ----------

def understand(text, audio, language):
    if API_KEY:
        try:
            with st.spinner("Gemini aap ki baat samajh raha hai..."):
                return core.analyze(text, audio, API_KEY, language)
        except Exception as exc:
            print("Gemini error:", exc)
            st.warning("Gemini se rabta nahi hua, is liye backup mode chal raha hai.")
    if text:
        return core.analyze_offline(text)
    st.error("Awaaz abhi samajh nahi aa sakti. Likh kar batayein. Jaan ko khatra ho to Edhi 115 ya Chhipa 1020 par call karein.")
    return None


def new_need_page():
    st.title("Apni zaroorat batayein")
    if not API_KEY:
        st.warning("Gemini API key nahi mili. Abhi sirf likhi hui baat backup mode mein chalegi.")
    language = st.radio("Zabaan", ["Roman Urdu", "اردو", "English"], horizontal=True)
    audio = st.audio_input("Bol kar batayein")
    text = st.text_area("Ya likh kar batayein", placeholder="Mere walid ka dialysis hai, main Nazimabad mein rehta hun...").strip()
    if st.button("Aage barhein", type="primary", use_container_width=True):
        if not audio and not text:
            st.warning("Pehle kuch bolein ya likhein.")
        else:
            need = understand(text, audio.getvalue() if audio else None, language)
            if need:
                st.session_state.need = need
                st.session_state.summary = need.public_summary
                st.session_state.target = min(max(need.amount, 500), 5_000_000)
                st.session_state.people = min(max(need.people, 1), 100)

    need = st.session_state.get("need")
    if not need:
        return
    st.divider()
    if need.category == "emergency":
        st.error("🚨 Jaan ko khatra hai to case ka intezar na karein. Abhi call karein: **Edhi 115** ya **Chhipa 1020**")
    st.caption("Aap ne kaha:")
    st.text(need.transcript)
    st.write(f"**{need.category.title()} · {URGENCY[need.urgency]} · {need.area or 'Ilaqa nahi bataya'}**")
    if need.question:
        st.info(f"{need.question} (jawab upar likh kar dobara button dabayein)")

    services = core.match_services(need)
    if services:
        with st.expander("Yahan seedha bhi rabta kar sakte hain", expanded=need.category in ("emergency", "blood")):
            for s in services:
                phone = f"📞 {s['phone']} · " if s["phone"] else ""
                maps = "https://www.google.com/maps/search/?api=1&query=" + quote_plus(f"{s['name']} Karachi")
                st.markdown(f"**{s['name']}**: {s['help']}  \n{phone}[Google Maps]({maps}) · [Source]({s['source']})")
            st.caption("Jane se pehle confirm kar lein. Yeh idare Wasila ke partner nahi hain.")

    st.subheader("Case idare ko bhejein")
    orgs = {u["id"]: f"{u['name']} - {u['about']}" for u in store.all("users") if u["role"] == "org"}
    with st.form("case"):
        summary = st.text_area("Donor ko yeh nazar aayega (naam ya phone na likhein)", key="summary")
        target = st.number_input("Kitni raqam chahiye (Rs)", min_value=500, max_value=5_000_000, step=500, key="target")
        people = st.number_input("Kitne logon ke liye?", min_value=1, max_value=100, key="people")
        ids = list(orgs)
        best = ORG_FOR.get(need.category)
        org_id = st.selectbox("Kaun sa idara verify kare?", ids, index=ids.index(best) if best in ids else 0, format_func=orgs.get)
        photo = st.file_uploader("Saboot ki photo, jaise parcha ya bill (sirf idara dekhega)", ["jpg", "jpeg", "png"])
        agree = st.checkbox("Idara meri maloomat dekh sakta hai, aur photo Gemini se check ho sakti hai")
        if st.form_submit_button("Case bhejein", type="primary"):
            if not agree or not summary.strip():
                st.warning("Khulasa aur ijazat dono zaroori hain.")
                return
            jpeg = check = None
            if photo:
                try:
                    jpeg = core.shrink_image(photo.getvalue())
                except Exception:
                    st.error("Yeh photo khul nahi saki. Doosri photo lagayein.")
                    return
                if API_KEY:
                    try:
                        with st.spinner("Gemini kaghaz parh raha hai..."):
                            check = core.check_document(jpeg, need.transcript, API_KEY)
                    except Exception as exc:
                        print("Gemini error:", exc)
            core.create_case(store, user["id"], org_id, need, summary.strip(), target, jpeg, check, people)
            del st.session_state["need"]
            st.session_state.flash = "Case idare ko chala gaya."
            st.switch_page(PAGES["my_cases"])


def my_cases_page():
    st.title("Meri zarooratein")
    if "flash" in st.session_state:
        st.success(st.session_state.pop("flash"))
    donations, who = store.all("donations"), names()
    cases = newest(c for c in store.all("cases") if c["needy_id"] == user["id"])
    if not cases:
        st.write("Abhi koi case nahi hai.")
    for case in cases:
        with st.container(border=True):
            case_header(case)
            st.caption(f"Idara: {who.get(case['org_id'])}")
            if case["status"] in ("verified", "completed"):
                progress(case, donations)
            if case["org_note"]:
                st.text(f"Idare ka paigham: {case['org_note']}")


# ---------- Idara ----------

def show_check(check):
    label = {"yes": "Kaghaz daawe se milta hai", "partly": "Kuch hissa milta hai", "no": "Kaghaz daawe se nahi milta", "unclear": "Wazeh nahi"}
    st.markdown(f"**Gemini ka mashwara:** {label[check['supports_claim']]} ({check['document_type']})")
    for fact in check["facts"]:
        st.text(f"• {fact}")
    for concern in check["concerns"]:
        st.text(f"⚠️ {concern}")
    st.caption("AI ghalti kar sakta hai. Faisla idare ka hai.")


def show_duplicates(case, cases, who):
    matches = core.find_duplicates(case, cases, who)
    if not matches:
        return
    st.warning("⚠️ Mumkin duplicate. Pehle check karein, phir faisla karein.")
    for other, reasons in matches[:5]:
        org = who.get(other["org_id"], {}).get("name", "")
        st.text(f"#{other['id']} · {org} · {other['created'][:10]} · {STATUS[other['status']]}\nWajah: {', '.join(reasons)}")


def verify_page():
    st.title("Verification")
    who = {u["id"]: u for u in store.all("users")}
    order = {"high": 0, "medium": 1, "low": 2}
    everything = store.all("cases")
    cases = [c for c in everything if c["org_id"] == user["id"] and c["status"] == "pending"]
    cases.sort(key=lambda c: (order[c["urgency"]], c["created"]))
    if not cases:
        st.success("Koi case baqi nahi.")
    for case in cases:
        with st.container(border=True):
            case_header(case)
            person = who.get(case["needy_id"], {})
            st.caption(f"Darkhwast guzar: {person.get('name')} · {person.get('phone') or 'phone nahi diya'}")
            st.text(f"Asal baat: {case['transcript']}\nLog: {case.get('people') or 'nahi bataya'}")
            show_duplicates(case, everything, who)
            if case["document"]:
                st.image(base64.b64decode(case["document"]), width=350)
            else:
                st.caption("Koi kaghaz nahi lagaya gaya.")
            if case["doc_check"]:
                show_check(case["doc_check"])
            with st.form(f"verify-{case['id']}"):
                summary = st.text_area("Donor ko yeh dikhega (naam aur pata hata dein)", case["public_summary"])
                target = st.number_input("Manzoor raqam (Rs)", 500, 5_000_000, case["target"], 500)
                note = st.text_input("Kaise verify kiya, ya kyun reject kiya")
                left, right = st.columns(2)
                yes = left.form_submit_button("✅ Verify", use_container_width=True)
                no = right.form_submit_button("❌ Reject", use_container_width=True)
                if (yes or no) and not note.strip():
                    st.warning("Wajah likhna zaroori hai.")
                elif yes or no:
                    store.update("cases", case["id"], public_summary=summary.strip() or case["public_summary"],
                                 target=int(target), org_note=note.strip(), status="verified" if yes else "rejected")
                    st.rerun()


def org_cases_page():
    st.title("Hamare cases")
    donations = store.all("donations")
    cases = newest(c for c in store.all("cases") if c["org_id"] == user["id"] and c["status"] != "pending")
    if not cases:
        st.write("Abhi koi case nahi hai.")
    for case in cases:
        with st.container(border=True):
            case_header(case)
            if case["status"] == "rejected":
                st.text(f"Wajah: {case['org_note']}")
                continue
            remaining = progress(case, donations)
            if case["status"] == "verified" and remaining <= 0:
                with st.form(f"done-{case['id']}"):
                    note = st.text_input("Madad kaise pohanchayi?")
                    if st.form_submit_button("🎉 Mukammal karein"):
                        if note.strip():
                            store.update("cases", case["id"], status="completed", org_note=note.strip())
                            st.rerun()
                        st.warning("Tafseel likhein, donor yeh parhega.")


def paper_form_page():
    st.title("Kaghzi form se case")
    st.write("Form ki photo lein. Gemini record banayega, aap check kar ke save karein.")
    st.info("Demo hai, sirf farzi form istemal karein. Photo Gemini ko bheji jati hai.")
    if "flash" in st.session_state:
        st.success(st.session_state.pop("flash"))
    photo = st.file_uploader("Form ki photo", ["jpg", "jpeg", "png"])
    if st.button("Form parhein", type="primary", disabled=not photo):
        if not API_KEY:
            st.error("Gemini API key nahi mili.")
            return
        try:
            with st.spinner("Gemini form parh raha hai..."):
                jpeg = core.shrink_image(photo.getvalue())
                st.session_state.form = (core.read_paper_form(jpeg, API_KEY), jpeg, new_id())
        except Exception as exc:
            print("Gemini error:", exc)
            st.error("Form parha nahi ja saka. Saaf photo ke saath dobara koshish karein.")
            return
    if "form" not in st.session_state:
        return
    record, jpeg, key = st.session_state.form
    st.image(jpeg, width=350)
    for item in record.unclear:
        st.text(f"⚠️ {item}")
    kinds = ["emergency", "blood", "medical", "food", "education", "job", "financial", "other"]
    with st.form(f"paper-{key}"):
        name = st.text_input("Naam", record.name)
        phone = st.text_input("Phone", record.phone)
        area = st.text_input("Ilaqa", record.area)
        kind = st.selectbox("Zaroorat", kinds, index=kinds.index(record.category))
        people = st.number_input("Kitne logon ke liye?", 1, 100, min(max(record.people, 1), 100))
        target = st.number_input("Raqam (Rs)", 500, 5_000_000, min(max(record.amount, 500), 5_000_000), 500)
        summary = st.text_area("Khulasa (naam ya phone na likhein)", record.public_summary)
        if st.form_submit_button("Check kar liya, save karein"):
            if not name.strip() or not summary.strip():
                st.warning("Naam aur khulasa zaroori hain.")
                return
            person = store.put("users", new_id(), {
                "role": "needy", "name": name.strip(), "area": area.strip(), "phone": phone.strip(), "about": "", "walk_in": True})
            need = record.model_copy(update={"area": area.strip(), "category": kind})
            core.create_case(store, person, user["id"], need, summary.strip(), target, jpeg, people=people)
            del st.session_state["form"]
            st.session_state.flash = "Record ban gaya. Ab Verification mein dekhein."
            st.rerun()


def meals_page():
    st.title("Kal ke khane")
    if "flash" in st.session_state:
        st.success(st.session_state.pop("flash"))
    left, right = st.columns(2)
    per_person = left.number_input("Fi shakhs khane", 1, 3, 2)
    buffer = right.slider("Ehtiyati izafa (%)", 0, 30, 10)
    rows = core.estimate_meals(store.all("meals"), store.all("cases"), user["id"], per_person, buffer)
    if rows:
        st.metric("Kal ke kul khane (andaza)", f"{sum(r['Kal ke khane'] for r in rows):,}")
        st.dataframe(rows, hide_index=True, use_container_width=True)
        st.caption("Hisaab: (pichle 7 records ka ausat + nayi darkhwaston ke log × fi shakhs khane) + izafa. "
                   "Yeh andaza hai, aakhri faisla staff ka hai. Demo idaron ki purani ginti farzi hai.")
        if any(r["Din ka record"] < 3 for r in rows):
            st.caption("Jahan 3 din se kam record hai, wahan andaza kamzor hai.")
    else:
        st.write("Abhi koi record nahi. Neeche aaj ki ginti likhein.")
    st.subheader("Aaj ki ginti likhein")
    with st.form("meals", clear_on_submit=True):
        location = st.text_input("Jagah", placeholder="Korangi")
        served = st.number_input("Kitne khane diye?", 0, 100_000, 0)
        if st.form_submit_button("Save karein"):
            if location.strip():
                core.log_meals(store, user["id"], location, core.now()[:10], served)
                st.session_state.flash = "Ginti save ho gayi."
                st.rerun()
            st.warning("Jagah likhna zaroori hai.")


# ---------- Donor ----------

def donate_page():
    st.title("Verified cases")
    st.info("Demo donation: koi asli paisa nahi kat-ta. Raqam idare ke naam likhi jati hai, zaroorat mand ke nahi.")
    if "flash" in st.session_state:
        st.success(st.session_state.pop("flash"))
    donations, who = store.all("donations"), names()
    cases = newest(c for c in store.all("cases") if c["status"] == "verified")
    kinds = sorted({c["category"] for c in cases})
    kind = st.selectbox("Qism", ["Sab"] + kinds)
    shown = 0
    for case in cases:
        if kind not in ("Sab", case["category"]) or core.raised(donations, case["id"]) >= case["target"]:
            continue
        shown += 1
        with st.container(border=True):
            case_header(case)
            st.caption(f"Verify kiya: {who.get(case['org_id'])}")
            remaining = progress(case, donations)
            with st.form(f"donate-{case['id']}"):
                amount = st.number_input("Raqam (Rs)", 1, remaining, min(1000, remaining), key=f"amt-{case['id']}-{remaining}")
                if st.form_submit_button("💚 Demo donation karein"):
                    try:
                        core.donate(store, user["id"], case["id"], amount)
                        st.session_state.flash = f"Shukriya! {rupees(amount)} {who.get(case['org_id'])} ke naam likh diye gaye."
                        st.rerun()
                    except ValueError as exc:
                        st.error(str(exc))
    if not shown:
        st.write("Abhi koi khula case nahi hai.")


def my_donations_page():
    st.title("Meri donations")
    who = names()
    cases = {c["id"]: c for c in store.all("cases")}
    mine = newest(d for d in store.all("donations") if d["donor_id"] == user["id"])
    st.metric("Kul (demo)", rupees(sum(d["amount"] for d in mine)))
    for d in mine:
        case = cases[d["case_id"]]
        with st.container(border=True):
            st.markdown(f"**{rupees(d['amount'])}** → {who.get(d['org_id'])}")
            st.text(case["public_summary"])
            st.caption(STATUS[case["status"]])
            if case["status"] == "completed":
                st.text(f"Nateeja: {case['org_note']}")


def org_stats(org_id):
    cases = [c for c in store.all("cases") if c["org_id"] == org_id]
    a, b, c = st.columns(3)
    a.metric("Verified", sum(x["status"] in ("verified", "completed") for x in cases))
    b.metric("Mukammal", sum(x["status"] == "completed" for x in cases))
    c.metric("Donations (demo)", rupees(sum(d["amount"] for d in store.all("donations") if d["org_id"] == org_id)))


def orgs_page():
    st.title("Idare")
    for org in store.all("users"):
        if org["role"] == "org":
            with st.container(border=True):
                st.subheader(org["name"])
                st.text(f"{org['about']}\n{org['area']}")
                org_stats(org["id"])


# ---------- Profile (har role ki alag) ----------

def profile_page():
    st.title(user["name"])
    st.caption(ROLES[user["role"]])
    if user["role"] == "org":
        org_stats(user["id"])
    elif user["role"] == "donor":
        mine = [d for d in store.all("donations") if d["donor_id"] == user["id"]]
        a, b = st.columns(2)
        a.metric("Kul donation (demo)", rupees(sum(d["amount"] for d in mine)))
        b.metric("Cases mein madad", len({d["case_id"] for d in mine}))
    else:
        mine = [c for c in store.all("cases") if c["needy_id"] == user["id"]]
        a, b = st.columns(2)
        a.metric("Kul cases", len(mine))
        b.metric("Verified", sum(c["status"] in ("verified", "completed") for c in mine))
        st.caption("Donor ko aap ka naam aur phone kabhi nazar nahi aata.")
    with st.form("profile"):
        name = st.text_input("Naam", user["name"])
        area = st.text_input("Ilaqa", user["area"])
        phone = st.text_input("Phone", user["phone"])
        about = st.text_area("Taaruf", user["about"])
        if st.form_submit_button("Save karein"):
            if name.strip():
                store.update("users", user["id"], name=name.strip(), area=area.strip(), phone=phone.strip(), about=about.strip())
                st.rerun()
            st.warning("Naam zaroori hai.")


# ---------- Navigation ----------

PAGES = {}
if not user:
    st.navigation([st.Page(login_page, title="Wasila",icon="🤝")]).run()
else:
    PAGES["profile"] = st.Page(profile_page, title="Profile", icon="👤", url_path="profile")
    if user["role"] == "needy":
        PAGES["new"] = st.Page(new_need_page, title="Nayi zaroorat", icon="🎙️", url_path="new", default=True)
        PAGES["my_cases"] = st.Page(my_cases_page, title="Meri zarooratein", icon="📄", url_path="my-cases")
        menu = ["new", "my_cases", "profile"]
    elif user["role"] == "org":
        PAGES["verify"] = st.Page(verify_page, title="Verification", icon="🔎", url_path="verify", default=True)
        PAGES["cases"] = st.Page(org_cases_page, title="Hamare cases", icon="📄", url_path="cases")
        PAGES["paper"] = st.Page(paper_form_page, title="Kaghzi form", icon="📝", url_path="paper-form")
        PAGES["meals"] = st.Page(meals_page, title="Kal ke khane", icon="🍲", url_path="meals")
        menu = ["verify", "paper", "meals", "cases", "profile"]
    else:
        PAGES["donate"] = st.Page(donate_page, title="Verified cases", icon="💚", url_path="donate", default=True)
        PAGES["history"] = st.Page(my_donations_page, title="Meri donations", icon="📄", url_path="history")
        PAGES["orgs"] = st.Page(orgs_page, title="Idare", icon="🏢", url_path="orgs")
        menu = ["donate", "history", "orgs", "profile"]
    with st.sidebar:
        st.write(f"**{user['name']}**")
        st.caption(f"{ROLES[user['role']]} · Database: {store.name}")
        if st.button("Account badlein"):
            st.session_state.clear()
            st.rerun()
    st.navigation([PAGES[k] for k in menu]).run()
