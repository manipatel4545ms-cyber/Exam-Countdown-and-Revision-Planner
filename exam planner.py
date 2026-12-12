"""Exam Countdown and Revision Planner (Streamlit version).
Run with:  streamlit run app.py
"""

import json
import os
from datetime import date, datetime

import streamlit as st

FILE_NAME = "exams.json"
DATE_FORMAT = "%d-%m-%Y"
DIFFICULTY = {"1": ("Easy", 1),  "2": ("Medium", 2), "3": ("Hard", 3)}


def load_exams():
    try:
        with open(FILE_NAME, "r") as f:
            return json.load(f)
    except FileNotFoundError:
        return []
    except json.JSONDecodeError:
        os.replace(FILE_NAME, FILE_NAME + ".bak")
        st.warning("Data file was damaged. A copy is saved as exams.json.bak")
        return []


def save_exams(exams):
    with open(FILE_NAME, "w") as f:
        json.dump(exams, f, indent=2)


def days_left(exam):
    exam_date = datetime.strptime(exam["date"], DATE_FORMAT).date()
    return (exam_date - date.today()).days


st.set_page_config(page_title="Exam Planner", page_icon="📚")
st.title("📚 Exam countdown and revision planner")
exams = load_exams()

# Add exam (sidebar)
with st.sidebar.form("add_exam", clear_on_submit=True):
    st.subheader("Add an exam")
    name = st.text_input("Subject name", max_chars=40)
    exam_date = st.date_input("Exam date", min_value=date.today(),
                              format="DD-MM-YYYY")
    level = st.selectbox("Difficulty", list(DIFFICULTY),
                         format_func=lambda k: DIFFICULTY[k][0])
    if st.form_submit_button("Add exam"):
        if name.strip():
            exams.append({
                "subject": name.strip(),
                "date": exam_date.strftime(DATE_FORMAT),
                "difficulty": level,
                "progress": 0,
            })
            save_exams(exams)
            st.success("Exam added")
        else:
            st.error("Enter a subject name")

if not exams:
    st.info("No exams yet. Add your first one from the sidebar.")
    st.stop()

countdown, plan, manage = st.tabs(["Countdown", "Revision plan", "Manage"])

with countdown:
    upcoming_all = [e for e in exams if days_left(e) >= 0]
    if upcoming_all:
        nearest = min(upcoming_all, key=days_left)
        st.metric(f"Next exam: {nearest['subject']}",
                  f"{days_left(nearest)} days left")
    st.dataframe(
        [{
            "Subject": e["subject"],
            "Date": e["date"],
            "Days left": str(days_left(e)) if days_left(e) >= 0 else "Over",
            "Level": DIFFICULTY[e["difficulty"]][0],
            "Done": e["progress"],
        } for e in sorted(exams, key=days_left)],
        column_config={"Done": st.column_config.ProgressColumn(
            "Done", min_value=0, max_value=100, format="%d%%")},
        hide_index=True,
    )

with plan:
    upcoming = [e for e in exams if days_left(e) >= 0 and e["progress"] < 100]
    if not upcoming:
        st.info("No upcoming exams to plan for.")
    else:
        hours = st.number_input("Study hours available per day",
                                min_value=0.5, max_value=24.0,
                                value=4.0, step=0.5)
        # Harder, nearer and less finished subjects get more time
        weights = [
            DIFFICULTY[e["difficulty"]][1] * (100 - e["progress"]) / 100
            / max(days_left(e), 1)
            for e in upcoming
        ]
        total = sum(weights)
        ranked = sorted(zip(upcoming, weights), key=lambda x: x[1],
                        reverse=True)
        st.table([{
            "Priority": rank,
            "Subject": e["subject"],
            "Hours per day": f"{hours * w / total:.1f}",
            "Days left": days_left(e),
        } for rank, (e, w) in enumerate(ranked, start=1)])

with manage:
    i = st.selectbox(
        "Choose an exam", range(len(exams)),
        format_func=lambda n: f"{exams[n]['subject']} ({exams[n]['date']})")
    chosen = exams[i]
    percent = st.slider(
        "Revision completed (%)", 0, 100, chosen["progress"],
        key=f"progress_{i}_{chosen['subject']}_{chosen['date']}")
    left_col, right_col = st.columns(2)
    if left_col.button("Save progress", type="primary"):
        chosen["progress"] = percent
        save_exams(exams)
        st.rerun()
    if right_col.button("Delete exam"):
        exams.pop(i)
        save_exams(exams)
        st.rerun()