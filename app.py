import streamlit as st
import pandas as pd
from datetime import date, datetime
from database import SessionLocal, engine, Base
from models import Lead

Base.metadata.create_all(bind=engine)
db = SessionLocal()

st.title("🎓 Smart Scholar 360")

# ================= LOGIN =================

COUNSELLORS = ["Akash", "Bikash", "Niraj", "Alka", "Isha", "Admin"]

if "user" not in st.session_state:
    st.session_state.user = None

if not st.session_state.user:
    st.subheader("🔐 Counsellor Login")
    user = st.selectbox("Select Your Name", COUNSELLORS)
    if st.button("Login"):
        st.session_state.user = user
        st.rerun()
    st.stop()

st.sidebar.success(f"👤 {st.session_state.user}")

if st.sidebar.button("Logout"):
    st.session_state.user = None
    st.rerun()

menu = st.sidebar.selectbox(
    "Menu",
    ["Dashboard", "Add Lead", "View Leads", "Today Follow-ups", "Bulk Upload"]
)

# ================= DATA ACCESS =================

def get_leads():
    if st.session_state.user == "Admin":
        return db.query(Lead).all()
    return db.query(Lead).filter(Lead.counsellor == st.session_state.user).all()

# ================= DASHBOARD =================

if menu == "Dashboard":

    leads = get_leads()

    total = len(leads)
    new = len([l for l in leads if l.status == "New"])
    interested = len([l for l in leads if l.status == "Interested"])
    converted = len([l for l in leads if l.status == "Converted"])

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Leads", total)
    col2.metric("New", new)
    col3.metric("Interested", interested)
    col4.metric("Converted", converted)

    source_data = {}
    for lead in leads:
        source_data[lead.source] = source_data.get(lead.source, 0) + 1

    st.bar_chart(source_data)

    # ADMIN PANEL
    if st.session_state.user == "Admin":

        st.subheader("👨‍💼 Counsellor Performance")

        all_leads = db.query(Lead).all()
        performance = {}

        for lead in all_leads:
            c = lead.counsellor or "Not Assigned"

            if c not in performance:
                performance[c] = {"total": 0, "converted": 0}

            performance[c]["total"] += 1

            if lead.status == "Converted":
                performance[c]["converted"] += 1

        st.dataframe([
            {
                "Counsellor": c,
                "Total Leads": performance[c]["total"],
                "Converted": performance[c]["converted"],
                "Conversion %": round(
                    (performance[c]["converted"] /
                     performance[c]["total"]) * 100, 1
                ) if performance[c]["total"] else 0
            }
            for c in performance
        ])

        st.subheader("🔥 Hot Leads")
        for lead in all_leads:
            if lead.temperature == "Hot" and lead.status not in ["Converted", "Not Interested"]:
                st.write(lead.name, lead.counsellor)

        st.subheader("⏰ Overdue Follow-ups")
        today = date.today()

        for lead in all_leads:
            if lead.followup_date:
                f_date = datetime.strptime(lead.followup_date, "%Y-%m-%d").date()
                if f_date < today and lead.status not in ["Converted", "Not Interested"]:
                    st.error(f"{lead.name} → {lead.counsellor}")

        st.subheader("🧓 Lead Ageing")

        for lead in all_leads:
            if lead.created_date:
                c_date = datetime.strptime(lead.created_date, "%Y-%m-%d").date()
                age = (today - c_date).days
                if age > 5 and lead.status not in ["Converted", "Not Interested"]:
                    st.warning(f"{lead.name} → {age} days")

# ================= ADD LEAD =================

if menu == "Add Lead":

    name = st.text_input("Student Name")
    phone = st.text_input("Contact No")
    parent_phone = st.text_input("Parent Contact No")
    class_name = st.text_input("Stream")
    school = st.text_input("School Name")

    source = st.selectbox("Source", ["Walk-in", "Facebook", "Seminar", "Just Dial", "AISensy"])

    if st.button("Save Lead"):

        lead = Lead(
            name=name,
            phone=phone,
            parent_phone=parent_phone,
            class_name=class_name,
            school=school,
            source=source,
            counsellor=st.session_state.user,
            temperature="Cold",
            status="New",
            created_date=str(date.today())
        )

        db.add(lead)
        db.commit()

        st.success("Lead Added")

# ================= VIEW LEADS =================

# ================= VIEW LEADS =================

if menu == "View Leads":

    st.subheader("📋 Manage Leads")

    search = st.text_input("🔍 Search by Name / Phone / School")

    leads = get_leads()

    # SEARCH FILTER
    if search:
        leads = [l for l in leads if
                 search.lower() in l.name.lower()
                 or search in l.phone
                 or search.lower() in l.school.lower()]
        st.session_state.page = 1

    # PAGINATION SETTINGS
    page_size = st.selectbox("Leads per page", [5, 10, 20], index=1)

    if "page" not in st.session_state:
        st.session_state.page = 1

    total_leads = len(leads)
    total_pages = (total_leads - 1) // page_size + 1

    start = (st.session_state.page - 1) * page_size
    end = start + page_size
    leads = leads[start:end]

    # PAGINATION CONTROLS
    col1, col2, col3 = st.columns([1,2,1])

    with col1:
        if st.button("⬅️ Previous") and st.session_state.page > 1:
            st.session_state.page -= 1
            st.rerun()

    with col3:
        if st.button("Next ➡️") and st.session_state.page < total_pages:
            st.session_state.page += 1
            st.rerun()

    with col2:
        st.markdown(f"### Page {st.session_state.page} / {total_pages}")

    st.write(f"Total Leads: {total_leads}")

    # LEAD CARDS
    for lead in leads:

        with st.container():

            st.markdown("""
            <div style='padding:15px;border-radius:12px;border:1px solid #ddd;margin-bottom:10px'>
            """, unsafe_allow_html=True)

            col1, col2 = st.columns([3,2])

            with col1:
                st.markdown(f"### 👤 {lead.name}")
                st.write(f"🏫 {lead.school}")
                st.write(f"📚 {lead.class_name}")

                st.markdown(
                    f"""
                    <a href="tel:{lead.phone}">
                        <button style="background-color:#4CAF50;color:white;
                        border:none;padding:8px 14px;border-radius:8px">
                        📞 {lead.phone}
                        </button>
                    </a>
                    """,
                    unsafe_allow_html=True
                )

            with col2:

                counsellor = st.selectbox(
                    "Assign Counsellor",
                    ["Akash", "Bikash", "Niraj", "Alka", "Isha"],
                    index=["Akash", "Bikash", "Niraj", "Alka", "Isha"].index(lead.counsellor)
                    if lead.counsellor in ["Akash", "Bikash", "Niraj", "Alka", "Isha"] else 0,
                    key=f"c{lead.id}"
                )

                status = st.selectbox(
                    "Status",
                    ["New", "Contacted", "Interested", "Converted", "Not Interested"],
                    index=["New", "Contacted", "Interested", "Converted", "Not Interested"].index(lead.status),
                    key=f"s{lead.id}"
                )

                st.write(f"🔥 {lead.temperature}")

                if lead.followup_date:
                    st.write(f"📅 {lead.followup_date}")

            st.markdown("### Update Lead")

            col3, col4, col5 = st.columns(3)

            temperature = col3.selectbox(
                "Lead Type",
                ["Cold", "Warm", "Hot"],
                index=["Cold", "Warm", "Hot"].index(lead.temperature or "Cold"),
                key=f"t{lead.id}"
            )

            f_date = col4.date_input("Follow-up", key=f"f{lead.id}")

            remark = col5.text_input("Remark", key=f"r{lead.id}")

            colu, cold = st.columns(2)

            if colu.button("💾 Update", key=f"u{lead.id}"):

                lead.counsellor = counsellor
                lead.status = status
                lead.temperature = temperature
                lead.followup_date = str(f_date)

                old = lead.remarks or ""
                lead.remarks = old + f"{date.today()} → {remark}\n"

                db.commit()
                st.success("Updated ✅")

            if cold.button("🗑 Delete", key=f"d{lead.id}"):

                db.delete(lead)
                db.commit()
                st.rerun()

            if lead.remarks:
                with st.expander("📜 Remark History"):
                    st.text(lead.remarks)

            st.markdown("</div>", unsafe_allow_html=True)

# ================= TODAY FOLLOW-UP =================

if menu == "Today Follow-ups":

    today = str(date.today())

    if st.session_state.user == "Admin":
        leads = db.query(Lead).filter(Lead.followup_date == today).all()
    else:
        leads = db.query(Lead).filter(
            Lead.followup_date == today,
            Lead.counsellor == st.session_state.user
        ).all()

    for lead in leads:
        st.write(lead.name, lead.phone)

# ================= BULK UPLOAD =================

# ================= BULK UPLOAD =================

if menu == "Bulk Upload":

    st.subheader("📥 Bulk Upload Leads")

    file = st.file_uploader("Upload Excel File", type=["xlsx"])

    if file:

        df = pd.read_excel(file)

        st.success("File uploaded successfully ✅")
        st.dataframe(df)

        st.markdown("### 🎯 Bulk Lead Settings")

        col1, col2 = st.columns(2)

        with col1:
            bulk_counsellor = st.selectbox(
                "Assign Counsellor",
                ["Akash", "Bikash", "Niraj", "Alka", "Isha"],
                index=0
            )

        with col2:
            bulk_followup = st.date_input("📅 Follow-up Date")

        bulk_source = st.selectbox(
            "Lead Source",
            ["Bulk Upload", "Seminar", "Facebook", "Just Dial", "AISensy"]
        )

        if st.button("🚀 Process & Upload All Leads"):

            for _, row in df.iterrows():

                lead = Lead(
                    name=row["NAME"],
                    phone=str(row["CONTACT NO"]),
                    parent_phone=str(row["PARENTS CONTACT NO"]),
                    class_name=row["STREAM"],
                    school=row["SCHOOL NAME"],
                    source=bulk_source,
                    counsellor=bulk_counsellor,
                    temperature="Cold",
                    status="New",
                    followup_date=str(bulk_followup),
                    created_date=str(date.today())
                )

                db.add(lead)

            db.commit()

            st.success("🎉 All leads uploaded & assigned successfully!")