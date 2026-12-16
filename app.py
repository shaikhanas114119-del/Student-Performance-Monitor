import copy
import math
from datetime import date
import pandas as pd
import streamlit as st
from Data.academic_config import STREAMS, SUBJECTS
from Utils.prediction_history import (
    get_latest_prediction,
    get_performance_category,
    get_prediction_history,
    get_previous_prediction,
    save_prediction,
)

# =========================================================
# PAGE CONFIGURATION
# =========================================================

st.set_page_config(
    page_title="Student Performance Monitor",
    page_icon="🎓",
    layout="wide"
)

# =========================================================
# TEMPORARY SESSION USER STORAGE
# =========================================================

# =========================================================
# TEMPORARY USER STORAGE
# =========================================================

if "users" not in st.session_state:
    st.session_state.users = {
        "student": {
            "password": "1234",
            "name": "Demo Student",
            "standard": "12",
            "division": "A",
            "roll_no": "12",
            "college": "Demo College",

            "profile": {},
            "education": {},
            "subjects": [],
            "prediction": None,
            "prediction_inputs": {},
            "prediction_history": []
        }
    }

# =========================================================
# SESSION STATE INITIALIZATION
# =========================================================

DEFAULT_PAGE = "🏠 Dashboard"

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if "student" not in st.session_state:
    st.session_state.student = {}

if "profile" not in st.session_state:
    st.session_state.profile = {}

if "education" not in st.session_state:
    st.session_state.education = {}

if "subjects" not in st.session_state:
    st.session_state.subjects = []

if "prediction_history" not in st.session_state:
    st.session_state.prediction_history = []

if "prediction" not in st.session_state:
    st.session_state.prediction = None

if "prediction_inputs" not in st.session_state:
    st.session_state.prediction_inputs = {}

if "editing_subject_index" not in st.session_state:
    st.session_state.editing_subject_index = None

if "page" not in st.session_state:
    st.session_state.page = DEFAULT_PAGE


def get_current_username():
    student = st.session_state.get("student", {})
    username = student.get("username")
    if username and username in st.session_state.get("users", {}):
        return username
    return None


def sync_current_user_data(key, value):
    username = get_current_username()
    if username:
        st.session_state.users[username][key] = copy.deepcopy(value)


def reset_active_session_state():
    st.session_state.logged_in = False
    st.session_state.student = {}
    st.session_state.profile = {}
    st.session_state.education = {}
    st.session_state.subjects = []
    st.session_state.prediction_history = []
    st.session_state.prediction = None
    st.session_state.prediction_inputs = {}
    st.session_state.editing_subject_index = None
    st.session_state.pop("profile_saved_success", None)
    st.session_state.pop("education_saved_success", None)
    st.session_state.pop("study_plan_saved_success", None)
    st.session_state.pop("study_plan_last_rec", None)
    for k in list(st.session_state.keys()):
        if k.startswith("study_plan_hours_"):
            st.session_state.pop(k, None)
    st.session_state.pop("new_subject_recent_score_manual", None)
    st.session_state.pop("preset_subject_selection", None)
    st.session_state.pop("pred_study_hours", None)
    st.session_state.pop("pred_attendance", None)
    st.session_state.pop("pred_sleep_hours", None)
    st.session_state.pop("pred_part_time_job", None)
    st.session_state.page = DEFAULT_PAGE


def _select_index(options, value, default=0):
    if value in options:
        return options.index(value)
    return default


def normalize_stream_name(stream):
    if stream == "Arts / Humanities":
        return "Arts/Humanities"
    return stream


def analyze_subject(subject):
    name = subject.get("name", "Subject")
    score = float(subject.get("score", 0.0))
    recent_score = float(subject.get("recent_score", score))
    study_time = float(subject.get("study_time", 0.0))
    confidence = int(subject.get("confidence", 5))
    difficulty = subject.get("difficulty", "Medium")

    delta = round(recent_score - score, 2)
    if delta <= -5:
        trend = "Declining"
    elif delta >= 5:
        trend = "Improving"
    else:
        trend = "Stable"

    risk_points = 0
    reasons = []

    if score < 50:
        risk_points += 4
        reasons.append(f"Current score is low ({score:.1f}% < 50%)")
    elif score < 70:
        risk_points += 2
        reasons.append(f"Current score needs strengthening ({score:.1f}% < 70%)")
    elif score >= 85:
        risk_points -= 1
        reasons.append(f"Current score is strong ({score:.1f}%)")

    if delta <= -5:
        risk_points += 2
        reasons.append(
            f"Recent test score declined ({recent_score:.1f}% vs {score:.1f}%)"
        )
    elif delta >= 5:
        risk_points -= 1
        reasons.append(
            f"Recent test score improved (+{delta:.1f}%)"
        )

    if confidence <= 4:
        risk_points += 2
        reasons.append(f"Low confidence ({confidence}/10)")
    elif confidence <= 6:
        risk_points += 1
        reasons.append(f"Moderate confidence ({confidence}/10)")

    if difficulty == "Hard":
        risk_points += 1
        reasons.append("Marked as Hard difficulty")

    if study_time < 1.0 and score < 75:
        risk_points += 1
        reasons.append(f"Low study allocation ({study_time:.1f} hrs/day)")

    if score < 50 or risk_points >= 4:
        priority = "High"
    elif risk_points >= 2:
        priority = "Medium"
    else:
        priority = "Low"

    if not reasons:
        reasons.append("Metrics indicate steady performance")

    return {
        "name": name,
        "score": score,
        "recent_score": recent_score,
        "delta": delta,
        "trend": trend,
        "study_time": study_time,
        "confidence": confidence,
        "difficulty": difficulty,
        "priority": priority,
        "reasons": reasons,
    }


# =========================================================
# CUSTOM NAVIGATION
# =========================================================

def navigation():
    st.sidebar.markdown("# 🎓 Student Monitor")

    if st.session_state.student:
        st.sidebar.write(
            f"**{st.session_state.student.get('name', 'Student')}**"
        )

    st.sidebar.markdown("---")

    pages = [
        "🏠 Dashboard",
        "👤 Profile",
        "🎓 Education",
        "📚 Subjects",
        "🧠 Academic Analysis",
        "📅 Study Plan",
        "📊 Performance Prediction",
        "📈 Results",
        "ℹ️ About"
    ]

    for page in pages:
        if st.sidebar.button(
            page,
            width="stretch"
        ):
            st.session_state.page = page
            st.rerun()

    st.sidebar.markdown("---")

    if st.sidebar.button(
        "🚪 Logout",
        width="stretch"
    ):
        reset_active_session_state()
        st.rerun()


# =========================================================
# LOGIN PAGE
# =========================================================

# =========================================================
# LOGIN / REGISTRATION
# =========================================================

def login_page():

    st.markdown(
        """
        <div style="text-align:center;">
            <h1>🎓 Student Performance Monitor</h1>
            <p>Student Performance & Academic Analysis System</p>
        </div>
        """,
        unsafe_allow_html=True
    )

    st.markdown("---")

    col1, col2, col3 = st.columns([1, 2, 1])

    with col2:

        # =================================================
        # LOGIN / REGISTER TABS
        # =================================================

        login_tab, register_tab = st.tabs(
            ["🔐 Login", "📝 Create Account"]
        )

        # =================================================
        # LOGIN
        # =================================================

        with login_tab:

            st.subheader("👨‍🎓 Student Login")

            username = st.text_input(
                "Username",
                placeholder="Enter username",
                key="login_username"
            )

            password = st.text_input(
                "Password",
                type="password",
                placeholder="Enter password",
                key="login_password"
            )

            if st.button(
                "🔐 Login",
                width="stretch",
                key="login_button"
            ):

                username = username.strip()
                password = password.strip()

                # -------------------------------
                # EMPTY FIELD CHECK
                # -------------------------------

                if not username or not password:

                    st.error(
                        "Please enter both username and password."
                    )

                # -------------------------------
                # USERNAME CHECK
                # -------------------------------

                elif username not in st.session_state.users:

                    st.error(
                        "Username does not exist. Please create an account."
                    )

                # -------------------------------
                # PASSWORD CHECK
                # -------------------------------

                elif (
                    st.session_state.users[username]["password"]
                    != password
                ):

                    st.error(
                        "Incorrect password."
                    )

                # -------------------------------
                # SUCCESSFUL LOGIN
                # -------------------------------

                else:

                    student_data = st.session_state.users[username]

                    # Reset transient session data before hydrating the newly logged-in user
                    reset_active_session_state()

                    # Login status
                    st.session_state.logged_in = True

                    # Load student's saved temporary data (deep-copied for user isolation)
                    saved_profile = copy.deepcopy(
                        student_data.get("profile", {})
                    )

                    # Current student
                    st.session_state.student = {
                        "username": username,
                        "name": student_data.get(
                            "name",
                            username
                        ),
                        "standard": student_data.get(
                            "standard",
                            ""
                        ),
                        "division": student_data.get(
                            "division",
                            ""
                        ),
                        "roll_no": student_data.get(
                            "roll_no",
                            ""
                        ),
                        "college": student_data.get(
                            "college",
                            ""
                        ),
                        **saved_profile
                    }

                    st.session_state.profile = saved_profile

                    st.session_state.education = copy.deepcopy(
                        student_data.get("education", {})
                    )

                    st.session_state.subjects = copy.deepcopy(
                        student_data.get("subjects", [])
                    )

                    st.session_state.prediction_history = copy.deepcopy(
                        student_data.get("prediction_history", [])
                    )

                    saved_prediction = student_data.get("prediction", None)
                    saved_inputs = copy.deepcopy(
                        student_data.get("prediction_inputs", {})
                    )

                    if saved_prediction is None and st.session_state.prediction_history:
                        latest_hist = st.session_state.prediction_history[-1]
                        saved_prediction = latest_hist.get("score")
                        saved_inputs = {
                            "Study Hours": latest_hist.get("study_hours", 0.0),
                            "Attendance": latest_hist.get("attendance", 0.0),
                            "Sleep Hours": latest_hist.get("sleep_hours", 0.0),
                            "Part-Time Job": latest_hist.get("part_time_job", "No"),
                        }

                    st.session_state.prediction = saved_prediction

                    st.session_state.prediction_inputs = saved_inputs

                    # Default page
                    st.session_state.page = DEFAULT_PAGE

                    st.success(
                        f"Welcome back, {student_data.get('name', username)}!"
                    )

                    st.rerun()

            st.markdown("---")

            st.info(
                "Demo Account\n\n"
                "Username: `student`\n\n"
                "Password: `1234`"
            )

        # =================================================
        # REGISTRATION
        # =================================================

        with register_tab:

            st.subheader("📝 Create Student Account")

            new_name = st.text_input(
                "Full Name",
                placeholder="Enter your full name",
                key="register_name"
            )

            new_username = st.text_input(
                "Username",
                placeholder="Choose a username",
                key="register_username"
            )

            new_password = st.text_input(
                "Password",
                type="password",
                placeholder="Create a password",
                key="register_password"
            )

            confirm_password = st.text_input(
                "Confirm Password",
                type="password",
                placeholder="Re-enter your password",
                key="register_confirm_password"
            )

            if st.button(
                "📝 Create Account",
                width="stretch",
                key="register_button"
            ):

                new_name = new_name.strip()
                new_username = new_username.strip()
                new_password = new_password.strip()
                confirm_password = confirm_password.strip()

                # -------------------------------
                # VALIDATION
                # -------------------------------

                if not new_name:

                    st.error(
                        "Please enter your full name."
                    )

                elif not new_username:

                    st.error(
                        "Please enter a username."
                    )

                elif not new_password:

                    st.error(
                        "Please create a password."
                    )

                elif new_username in st.session_state.users:

                    st.error(
                        "Username already exists. Please choose another."
                    )

                elif new_password != confirm_password:

                    st.error(
                        "Passwords do not match."
                    )

                elif len(new_password) < 4:

                    st.error(
                        "Password must contain at least 4 characters."
                    )

                # -------------------------------
                # CREATE ACCOUNT
                # -------------------------------

                else:

                    st.session_state.users[new_username] = {

                        "password": new_password,

                        "name": new_name,

                        "standard": "",

                        "division": "",

                        "roll_no": "",

                        "college": "",

                        # Future profile information
                        "profile": {},

                        # Future education information
                        "education": {},

                        # Future subject information
                        "subjects": [],

                        # Future prediction state & history
                        "prediction": None,
                        "prediction_inputs": {},
                        "prediction_history": []
                    }

                    st.success(
                        "Account created successfully! "
                        "You can now login."
                    )


# =========================================================
# DASHBOARD
# =========================================================

def dashboard():

    st.title("🏠 Student Dashboard")

    # =========================================================
    # STUDENT INFORMATION
    # =========================================================

    st.subheader("👨‍🎓 Student Information")

    # Get current student data
    student = st.session_state.get(
        "student",
        {}
    )

    # Get latest education data
    education = st.session_state.get(
        "education",
        {}
    )

    # If education is stored inside users, get the latest version
    username = student.get("username")

    if (
        username
        and "users" in st.session_state
        and username in st.session_state.users
    ):
        education = st.session_state.users[username].get(
            "education",
            education
        )

    # ---------------------------------------------------------
    # BASIC STUDENT DETAILS
    # ---------------------------------------------------------

    student_name = student.get("name") or "Not Added"

    division = student.get("division") or "Not Added"

    roll_no = student.get("roll_no") or "Not Added"

    # Education level
    education_level = education.get("level") or "Not Added"

    # ---------------------------------------------------------
    # DISPLAY BASIC INFORMATION
    # ---------------------------------------------------------

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric(
            "Student",
            student_name
        )

    with col2:
        st.metric(
            "Education Level",
            education_level
        )

    with col3:
        st.metric(
            "Division",
            division
        )

    with col4:
        st.metric(
            "Roll No.",
            roll_no
        )

    # ---------------------------------------------------------
    # EDUCATION DETAILS
    # ---------------------------------------------------------

    if education:

        st.markdown("#### 🎓 Current Education")

        if education_level == "Degree":

            col1, col2, col3 = st.columns(3)

            with col1:
                st.caption("College / University")
                st.write(
                    education.get("college") or "Not Added"
                )

            with col2:
                st.caption("Degree")
                st.write(
                    education.get("degree") or "Not Added"
                )

            with col3:
                st.caption("Branch / Specialization")
                st.write(
                    education.get("branch") or "Not Added"
                )

            col1, col2, col3 = st.columns(3)

            with col1:
                st.caption("Current Year")
                st.write(
                    education.get("year") or "Not Added"
                )

            with col2:
                st.caption("Current Semester")
                st.write(
                    education.get("semester") or "Not Added"
                )

            with col3:
                st.caption("Expected Graduation")
                grad_yr = education.get("graduation_year")
                st.write(
                    grad_yr if grad_yr is not None else "Not Added"
                )

        elif education_level == "10th":

            col1, col2, col3 = st.columns(3)

            with col1:
                st.caption("School")
                st.write(
                    education.get("school") or "Not Added"
                )

            with col2:
                st.caption("Board")
                st.write(
                    education.get("board") or "Not Added"
                )

            with col3:
                st.caption("Percentage")
                pct = education.get("percentage")
                st.write(
                    f"{float(pct):.1f}%" if pct is not None else "Not Added"
                )

        elif education_level in ["11th", "12th"]:

            col1, col2, col3, col4 = st.columns(4)

            with col1:
                st.caption("School")
                st.write(
                    education.get("school") or "Not Added"
                )

            with col2:
                st.caption("Board")
                st.write(
                    education.get("board") or "Not Added"
                )

            with col3:
                st.caption("Stream")
                st.write(
                    normalize_stream_name(education.get("stream")) or "Not Added"
                )

            with col4:
                st.caption("Percentage")
                pct = education.get("percentage")
                st.write(
                    f"{float(pct):.1f}%" if pct is not None else "Not Added"
                )

        elif education_level == "Diploma":

            col1, col2, col3, col4 = st.columns(4)

            with col1:
                st.caption("College / Institute")
                st.write(
                    education.get("college") or "Not Added"
                )

            with col2:
                st.caption("Diploma Course")
                st.write(
                    education.get("course") or "Not Added"
                )

            with col3:
                st.caption("Branch / Specialization")
                st.write(
                    education.get("branch") or "Not Added"
                )

            with col4:
                st.caption("Current Year")
                st.write(
                    education.get("year") or "Not Added"
                )

    st.write(
        f"Welcome, **{student.get('name', 'Student')}** 👋"
    )

    st.markdown("---")

    # =========================================================
    # A. ACADEMIC OVERVIEW
    # =========================================================

    st.subheader("📚 Academic Overview")

    subjects = st.session_state.get("subjects", [])
    if not isinstance(subjects, list):
        subjects = []

    valid_scores = []
    for subj in subjects:
        raw_score = subj.get("score") if isinstance(subj, dict) else None
        if raw_score is not None and not isinstance(raw_score, bool):
            try:
                val = float(raw_score)
                if math.isfinite(val):
                    valid_scores.append(val)
            except (TypeError, ValueError):
                pass

    avg_score_display = (
        f"{(sum(valid_scores) / len(valid_scores)):.1f}%"
        if valid_scores
        else "N/A"
    )

    ov_col1, ov_col2 = st.columns(2)
    with ov_col1:
        st.metric("Total Subjects", str(len(subjects)))
    with ov_col2:
        st.metric("Average Current Score", avg_score_display)

    if not subjects:
        st.info(
            "No subjects added yet. Add subjects to track scores and academic priorities."
        )
    elif not valid_scores:
        st.info("No valid subject scores available to calculate an average.")

    st.markdown("---")

    # =========================================================
    # B. ACADEMIC PRIORITIES
    # =========================================================

    st.subheader("🧠 Academic Priorities")

    if not subjects:
        st.info("Add subjects to view priority recommendations.")
    else:
        analyses = [analyze_subject(subj) for subj in subjects]
        high_priority = [a for a in analyses if a["priority"] == "High"]

        if not high_priority:
            st.success(
                "✅ No high-priority subjects right now. Keep maintaining your study consistency."
            )
        else:
            for item in high_priority[:3]:
                reason_text = "; ".join(item["reasons"])
                st.warning(
                    f"⚠️ **{item['name']}** ({item['score']:.1f}% | "
                    f"{item['study_time']:.1f} hrs/day) — {reason_text}."
                )
            if len(high_priority) > 3:
                st.caption(
                    f"Showing top 3 of {len(high_priority)} high-priority subjects. "
                    "Open Academic Analysis to view all."
                )

    st.markdown("---")

    # =========================================================
    # C. LATEST ML PREDICTION
    # =========================================================

    st.subheader("📊 Latest ML Prediction")

    history = get_prediction_history()
    latest = get_latest_prediction()

    if latest is not None:
        latest_score = float(latest.get("score", 0.0))
        latest_category = latest.get(
            "performance_level",
            get_performance_category(latest_score),
        )
        latest_date = latest.get("date") or "Recorded"
    elif st.session_state.get("prediction") is not None:
        latest_score = float(st.session_state["prediction"])
        latest_category = get_performance_category(latest_score)
        latest_date = "Current Session"
    else:
        latest_score = None
        latest_category = None
        latest_date = None

    if latest_score is None:
        st.info(
            "No performance prediction made yet. Visit Performance Prediction to estimate your exam score."
        )
    else:
        p_col1, p_col2, p_col3 = st.columns(3)
        with p_col1:
            st.metric("Latest Predicted Score", f"{latest_score:.2f} / 100")
        with p_col2:
            st.metric("Performance Category", latest_category)
        with p_col3:
            st.metric("Prediction Date", latest_date)

    st.markdown("---")

    # =========================================================
    # D. RECENT PREDICTION HISTORY
    # =========================================================

    st.subheader("🕒 Recent Prediction History")

    if not history:
        st.info("No saved prediction history yet.")
    else:
        preview_rows = [
            {
                "Timestamp": rec.get("date", ""),
                "Predicted Score": rec.get("score", 0.0),
                "Category": rec.get("performance_level", ""),
                "Study Hours": rec.get("study_hours", 0.0),
                "Attendance (%)": rec.get("attendance", 0.0),
            }
            for rec in history
        ]
        st.dataframe(
            pd.DataFrame(preview_rows),
            width="stretch",
            hide_index=True,
        )

    st.markdown("---")

    # =========================================================
    # E. QUICK NAVIGATION
    # =========================================================

    st.subheader("⚡ Quick Navigation")

    nav_targets = [
        ("📚 Subjects", "dash_nav_subjects"),
        ("🧠 Academic Analysis", "dash_nav_analysis"),
        ("📅 Study Plan", "dash_nav_study_plan"),
        ("📊 Performance Prediction", "dash_nav_prediction"),
    ]
    nav_cols = st.columns(len(nav_targets))
    for col, (target_page, btn_key) in zip(nav_cols, nav_targets):
        with col:
            if st.button(target_page, key=btn_key, width="stretch"):
                st.session_state.page = target_page
                st.rerun()


# =========================================================
# PROFILE
# =========================================================

def profile_page():

    st.title("👤 Student Profile")

    if st.session_state.pop("profile_saved_success", False):
        st.success(
            "Profile information saved successfully!"
        )

    student = st.session_state.get("student", {})
    saved_profile = st.session_state.get("profile", {})
    profile_source = {**student, **saved_profile}

    name = st.text_input(
        "Full Name",
        value=profile_source.get("name", "") or "",
        key="profile_name"
    )

    saved_dob_raw = profile_source.get("dob")
    default_dob = date.today()
    if saved_dob_raw:
        try:
            default_dob = date.fromisoformat(str(saved_dob_raw))
        except ValueError:
            default_dob = date.today()

    min_dob = date(1950, 1, 1)
    max_dob = date.today()
    if default_dob < min_dob:
        default_dob = min_dob
    elif default_dob > max_dob:
        default_dob = max_dob

    dob = st.date_input(
        "Date of Birth",
        value=default_dob,
        min_value=min_dob,
        max_value=max_dob,
        key="profile_dob"
    )

    gender_options = [
        "Prefer not to say",
        "Male",
        "Female",
        "Other"
    ]
    saved_gender = profile_source.get("gender", "Prefer not to say")
    gender_index = (
        gender_options.index(saved_gender)
        if saved_gender in gender_options
        else 0
    )

    gender = st.selectbox(
        "Gender",
        gender_options,
        index=gender_index,
        key="profile_gender"
    )

    col1, col2 = st.columns(2)
    with col1:
        division = st.text_input(
            "Division",
            value=profile_source.get("division", "") or "",
            key="profile_division"
        )
    with col2:
        roll_no = st.text_input(
            "Roll Number",
            value=profile_source.get("roll_no", "") or "",
            key="profile_roll_no"
        )

    phone = st.text_input(
        "Phone Number",
        value=profile_source.get("phone", "") or "",
        key="profile_phone"
    )

    email = st.text_input(
        "Email",
        value=profile_source.get("email", "") or "",
        key="profile_email"
    )

    city = st.text_input(
        "City",
        value=profile_source.get("city", "") or "",
        key="profile_city"
    )

    state = st.text_input(
        "State",
        value=profile_source.get("state", "") or "",
        key="profile_state"
    )

    address = st.text_area(
        "Address",
        value=profile_source.get("address", "") or "",
        key="profile_address"
    )

    if st.button(
        "💾 Save Profile",
        width="stretch"
    ):

        clean_name = name.strip()
        if not clean_name:
            st.error("Please enter your full name.")
            return

        profile_data = {
            "name": clean_name,
            "dob": str(dob),
            "gender": gender,
            "division": division.strip(),
            "roll_no": roll_no.strip(),
            "phone": phone.strip(),
            "email": email.strip(),
            "city": city.strip(),
            "state": state.strip(),
            "address": address.strip()
        }

        st.session_state.profile = copy.deepcopy(profile_data)
        st.session_state.student.update(profile_data)

        username = get_current_username()
        if username:
            user_record = st.session_state.users[username]
            user_record["name"] = profile_data["name"]
            user_record["division"] = profile_data["division"]
            user_record["roll_no"] = profile_data["roll_no"]
            user_record["profile"] = copy.deepcopy(profile_data)

        st.session_state.profile_saved_success = True
        st.rerun()


# =========================================================
# EDUCATION
# =========================================================

# =========================================================
# EDUCATION PAGE
# =========================================================

def education_page():

    st.title("🎓 Education Information")

    if st.session_state.pop("education_saved_success", False):
        st.success(
            "✅ Education information saved successfully!"
        )

    # -----------------------------------------------------
    # GET PREVIOUSLY SAVED EDUCATION
    # -----------------------------------------------------

    saved_education = st.session_state.get(
        "education",
        {}
    )

    board_options = [
        "CBSE",
        "ICSE",
        "State Board",
        "Other"
    ]

    # -----------------------------------------------------
    # EDUCATION LEVEL
    # -----------------------------------------------------

    education_levels = list(STREAMS.keys())

    previous_level = saved_education.get(
        "level",
        "12th"
    )

    if previous_level not in education_levels:
        previous_level = "12th"

    education_level = st.selectbox(
        "Education Level",
        education_levels,
        index=_select_index(education_levels, previous_level),
        key="education_level"
    )

    # =====================================================
    # 10TH
    # =====================================================

    if education_level == "10th":

        st.subheader("🏫 10th Standard Information")

        school_name = st.text_input(
            "School Name",
            value=saved_education.get(
                "school",
                ""
            ),
            key="education_school_10"
        )

        board = st.selectbox(
            "Board",
            board_options,
            index=_select_index(
                board_options,
                saved_education.get("board", "CBSE")
            ),
            key="education_board_10"
        )

        percentage = st.number_input(
            "Current Percentage",
            min_value=0.0,
            max_value=100.0,
            value=float(
                saved_education.get(
                    "percentage",
                    0.0
                )
            ),
            key="education_percentage_10"
        )

    # =====================================================
    # 11TH
    # =====================================================

    elif education_level == "11th":

        st.subheader("🏫 11th Standard Information")

        school_name = st.text_input(
            "School Name",
            value=saved_education.get(
                "school",
                ""
            ),
            key="education_school_11"
        )

        board = st.selectbox(
            "Board",
            board_options,
            index=_select_index(
                board_options,
                saved_education.get("board", "CBSE")
            ),
            key="education_board_11"
        )

        streams_11 = STREAMS["11th"]
        saved_stream_11 = normalize_stream_name(
            saved_education.get("stream", streams_11[0])
        )
        stream = st.selectbox(
            "Stream",
            streams_11,
            index=_select_index(streams_11, saved_stream_11),
            key="education_stream_11"
        )

        percentage = st.number_input(
            "Current Percentage",
            min_value=0.0,
            max_value=100.0,
            value=float(
                saved_education.get(
                    "percentage",
                    0.0
                )
            ),
            key="education_percentage_11"
        )

    # =====================================================
    # 12TH
    # =====================================================

    elif education_level == "12th":

        st.subheader("🏫 12th Standard Information")

        school_name = st.text_input(
            "School Name",
            value=saved_education.get(
                "school",
                ""
            ),
            key="education_school_12"
        )

        board = st.selectbox(
            "Board",
            board_options,
            index=_select_index(
                board_options,
                saved_education.get("board", "CBSE")
            ),
            key="education_board_12"
        )

        streams_12 = STREAMS["12th"]
        saved_stream_12 = normalize_stream_name(
            saved_education.get("stream", streams_12[0])
        )
        stream = st.selectbox(
            "Stream",
            streams_12,
            index=_select_index(streams_12, saved_stream_12),
            key="education_stream_12"
        )

        percentage = st.number_input(
            "Current Percentage",
            min_value=0.0,
            max_value=100.0,
            value=float(
                saved_education.get(
                    "percentage",
                    0.0
                )
            ),
            key="education_percentage_12"
        )

    # =====================================================
    # DIPLOMA
    # =====================================================

    elif education_level == "Diploma":

        st.subheader("🏫 Diploma Information")

        college = st.text_input(
            "College / Institute",
            value=saved_education.get(
                "college",
                ""
            ),
            key="education_college"
        )

        diploma_course = st.text_input(
            "Diploma Course",
            value=saved_education.get(
                "course",
                ""
            ),
            key="education_course"
        )

        branch = st.text_input(
            "Branch / Specialization",
            value=saved_education.get(
                "branch",
                ""
            ),
            key="education_branch"
        )

        diploma_years = [
            "1st Year",
            "2nd Year",
            "3rd Year"
        ]
        current_year = st.selectbox(
            "Current Year",
            diploma_years,
            index=_select_index(
                diploma_years,
                saved_education.get("year", "1st Year")
            ),
            key="education_diploma_year"
        )

    # =====================================================
    # DEGREE
    # =====================================================

    elif education_level == "Degree":

        st.subheader("🎓 Degree Information")

        college = st.text_input(
            "College / University",
            value=saved_education.get(
                "college",
                ""
            ),
            key="education_degree_college"
        )

        degree = st.text_input(
            "Degree",
            value=saved_education.get(
                "degree",
                ""
            ),
            key="education_degree"
        )

        branch = st.text_input(
            "Branch / Specialization",
            value=saved_education.get(
                "branch",
                ""
            ),
            key="education_degree_branch"
        )

        col1, col2 = st.columns(2)

        with col1:

            degree_years = [
                "1st Year",
                "2nd Year",
                "3rd Year",
                "4th Year"
            ]
            current_year = st.selectbox(
                "Current Year",
                degree_years,
                index=_select_index(
                    degree_years,
                    saved_education.get("year", "1st Year")
                ),
                key="education_degree_year"
            )

        with col2:

            degree_semesters = [
                "Semester 1",
                "Semester 2",
                "Semester 3",
                "Semester 4",
                "Semester 5",
                "Semester 6",
                "Semester 7",
                "Semester 8"
            ]
            current_semester = st.selectbox(
                "Current Semester",
                degree_semesters,
                index=_select_index(
                    degree_semesters,
                    saved_education.get("semester", "Semester 1")
                ),
                key="education_degree_semester"
            )

        graduation_year = st.number_input(
            "Expected Graduation Year",
            min_value=2024,
            max_value=2040,
            value=int(
                saved_education.get(
                    "graduation_year",
                    2029
                )
            ),
            key="education_graduation_year"
        )

    # =====================================================
    # SAVE EDUCATION DETAILS
    # =====================================================

    st.divider()

    if st.button(
        "💾 Save Education Details",
        width="stretch"
    ):

        # -----------------------------------------------
        # BASIC EDUCATION DATA
        # -----------------------------------------------

        education_data = {
            "level": education_level
        }

        # -----------------------------------------------
        # 10TH
        # -----------------------------------------------

        if education_level == "10th":

            education_data.update({
                "school": school_name.strip(),
                "board": board,
                "percentage": percentage
            })

        # -----------------------------------------------
        # 11TH
        # -----------------------------------------------

        elif education_level == "11th":

            education_data.update({
                "school": school_name.strip(),
                "board": board,
                "stream": stream,
                "percentage": percentage
            })

        # -----------------------------------------------
        # 12TH
        # -----------------------------------------------

        elif education_level == "12th":

            education_data.update({
                "school": school_name.strip(),
                "board": board,
                "stream": stream,
                "percentage": percentage
            })

        # -----------------------------------------------
        # DIPLOMA
        # -----------------------------------------------

        elif education_level == "Diploma":

            education_data.update({
                "college": college.strip(),
                "course": diploma_course.strip(),
                "branch": branch.strip(),
                "year": current_year
            })

        # -----------------------------------------------
        # DEGREE
        # -----------------------------------------------

        elif education_level == "Degree":

            education_data.update({
                "college": college.strip(),
                "degree": degree.strip(),
                "branch": branch.strip(),
                "year": current_year,
                "semester": current_semester,
                "graduation_year": graduation_year
            })

        # -----------------------------------------------
        # SAVE TO SESSION AND USER RECORD
        # -----------------------------------------------

        st.session_state.education = copy.deepcopy(education_data)
        sync_current_user_data("education", education_data)
        st.session_state.education_saved_success = True
        st.rerun()


# =========================================================
# SUBJECTS
# =========================================================

def _on_new_subject_score_change():
    if not st.session_state.get("new_subject_recent_score_manual", False):
        st.session_state.new_subject_recent_score = float(
            st.session_state.get("new_subject_score", 50.0)
        )


def _on_new_subject_recent_score_change():
    st.session_state.new_subject_recent_score_manual = True


def subjects_page():

    st.title("📚 My Subjects")

    # =========================================================
    # SUBJECT STORAGE (CANONICAL: st.session_state.subjects)
    # =========================================================

    if (
        "subjects" not in st.session_state
        or not isinstance(st.session_state.subjects, list)
    ):
        st.session_state.subjects = []

    if "editing_subject_index" not in st.session_state:
        st.session_state.editing_subject_index = None

    if "new_subject_recent_score_manual" not in st.session_state:
        st.session_state.new_subject_recent_score_manual = False

    # =========================================================
    # OPTIONAL SUBJECT PRESETS FROM ACADEMIC CONFIG
    # =========================================================

    education = st.session_state.get("education", {})
    edu_level = education.get("level")
    edu_stream = normalize_stream_name(education.get("stream", "General"))
    if edu_level == "10th":
        edu_stream = "General"

    preset_candidates = SUBJECTS.get(edu_level, {}).get(edu_stream, [])
    existing_names = {
        s.get("name", "").strip().lower()
        for s in st.session_state.subjects
    }
    available_presets = [
        subj for subj in preset_candidates
        if subj.strip().lower() not in existing_names
    ]

    if preset_candidates:
        with st.expander(
            f"✨ Preset Subjects for {edu_level} ({edu_stream}) — Optional",
            expanded=False,
        ):
            if not available_presets:
                st.info("All preset subjects for your education stream are already added.")
            else:
                selected_presets = st.multiselect(
                    "Select subjects to add (optional)",
                    available_presets,
                    key="preset_subject_selection",
                )
                if st.button(
                    "➕ Add Selected Presets",
                    key="add_preset_subjects_btn",
                ):
                    if not selected_presets:
                        st.warning("Select at least one preset subject or add a custom subject below.")
                    else:
                        for preset_name in selected_presets:
                            if preset_name.strip().lower() not in existing_names:
                                st.session_state.subjects.append({
                                    "name": preset_name,
                                    "study_time": 1.0,
                                    "score": 50.0,
                                    "confidence": 5,
                                    "difficulty": "Medium",
                                    "recent_score": 50.0,
                                })
                                existing_names.add(preset_name.strip().lower())
                        sync_current_user_data("subjects", st.session_state.subjects)
                        st.session_state.pop("preset_subject_selection", None)
                        st.rerun()

    # =========================================================
    # ADD SUBJECT (CUSTOM)
    # =========================================================

    st.subheader("➕ Add Subject")

    subject_name = st.text_input(
        "Subject Name",
        placeholder="e.g. Mathematics",
        key="new_subject_name"
    )

    col1, col2 = st.columns(2)

    with col1:

        study_time = st.number_input(
            "Study Time (hours/day)",
            min_value=0.0,
            max_value=24.0,
            value=1.0,
            step=0.5,
            key="new_subject_study_time"
        )

        score = st.number_input(
            "Current Score (%)",
            min_value=0.0,
            max_value=100.0,
            value=50.0,
            step=1.0,
            key="new_subject_score",
            on_change=_on_new_subject_score_change,
        )

    with col2:

        confidence = st.slider(
            "Confidence Level",
            1,
            10,
            5,
            key="new_subject_confidence"
        )

        difficulty = st.selectbox(
            "Difficulty Level",
            [
                "Easy",
                "Medium",
                "Hard"
            ],
            key="new_subject_difficulty"
        )

    if "new_subject_recent_score" not in st.session_state:
        st.session_state.new_subject_recent_score = float(score)

    recent_score = st.number_input(
        "Recent Test / Exam Score (%)",
        min_value=0.0,
        max_value=100.0,
        step=1.0,
        key="new_subject_recent_score",
        on_change=_on_new_subject_recent_score_change,
    )

    # =========================================================
    # ADD BUTTON
    # =========================================================

    if st.button(
        "➕ Add Subject",
        width="stretch"
    ):

        clean_name = subject_name.strip()

        if not clean_name:

            st.error(
                "Please enter a subject name."
            )

        elif any(
            s.get("name", "").strip().lower() == clean_name.lower()
            for s in st.session_state.subjects
        ):

            st.warning(
                f"{clean_name} already exists in your subjects."
            )

        else:

            subject = {
                "name": clean_name,
                "study_time": float(study_time),
                "score": float(score),
                "confidence": int(confidence),
                "difficulty": difficulty,
                "recent_score": float(recent_score)
            }

            # Add to canonical subject list and sync user record
            st.session_state.subjects.append(subject)
            sync_current_user_data("subjects", st.session_state.subjects)
            st.session_state.new_subject_recent_score_manual = False

            st.success(
                f"✅ {clean_name} added successfully!"
            )

            st.rerun()

    # =========================================================
    # CURRENT SUBJECTS
    # =========================================================

    st.markdown("---")

    st.subheader("📋 Current Subjects")

    subjects = st.session_state.subjects

    if not subjects:

        st.info(
            "No subjects added yet. Add your first subject above."
        )

    else:

        # Number of subjects
        st.write(
            f"**Total Subjects: {len(subjects)}**"
        )

        difficulty_options = ["Easy", "Medium", "Hard"]

        for index, subject in enumerate(subjects):

            st.markdown("---")

            col1, col2, col3 = st.columns(
                [4, 4, 2]
            )

            # -------------------------------------------------
            # SUBJECT NAME + STUDY TIME
            # -------------------------------------------------

            with col1:

                st.markdown(
                    f"### 📘 {subject.get('name', 'Subject')}"
                )

                st.write(
                    f"Study Time: "
                    f"{subject.get('study_time', 0):.1f} hrs/day"
                )

                st.write(
                    f"Recent Test Score: "
                    f"{subject.get('recent_score', 0):.1f}%"
                )

            # -------------------------------------------------
            # PERFORMANCE DETAILS
            # -------------------------------------------------

            with col2:

                st.write(
                    f"Score: "
                    f"{subject.get('score', 0):.1f}%"
                )

                st.write(
                    f"Confidence: "
                    f"{subject.get('confidence', 0)}/10"
                )

                st.write(
                    f"Difficulty: "
                    f"{subject.get('difficulty', 'Not Added')}"
                )

            # -------------------------------------------------
            # EDIT & DELETE
            # -------------------------------------------------

            with col3:

                edit_col, del_col = st.columns(2)

                with edit_col:
                    if st.button(
                        "✏️",
                        key=f"edit_subject_{index}",
                        width="stretch"
                    ):
                        st.session_state.editing_subject_index = index
                        st.rerun()

                with del_col:
                    if st.button(
                        "🗑️",
                        key=f"delete_subject_{index}",
                        width="stretch"
                    ):
                        st.session_state.subjects.pop(index)
                        if st.session_state.editing_subject_index == index:
                            st.session_state.editing_subject_index = None
                        elif (
                            st.session_state.editing_subject_index is not None
                            and st.session_state.editing_subject_index > index
                        ):
                            st.session_state.editing_subject_index -= 1
                        sync_current_user_data("subjects", st.session_state.subjects)
                        st.rerun()

            if st.session_state.editing_subject_index == index:

                st.markdown("#### ✏️ Edit Subject")

                edit_name = st.text_input(
                    "Subject Name",
                    value=subject.get("name", ""),
                    key=f"edit_subject_name_{index}"
                )

                e_col1, e_col2 = st.columns(2)

                with e_col1:
                    edit_study_time = st.number_input(
                        "Study Time (hours/day)",
                        min_value=0.0,
                        max_value=24.0,
                        value=float(subject.get("study_time", 1.0)),
                        step=0.5,
                        key=f"edit_subject_study_time_{index}"
                    )

                    edit_score = st.number_input(
                        "Current Score (%)",
                        min_value=0.0,
                        max_value=100.0,
                        value=float(subject.get("score", 50.0)),
                        step=1.0,
                        key=f"edit_subject_score_{index}"
                    )

                with e_col2:
                    edit_confidence = st.slider(
                        "Confidence Level",
                        1,
                        10,
                        int(subject.get("confidence", 5)),
                        key=f"edit_subject_confidence_{index}"
                    )

                    saved_diff = subject.get("difficulty", "Medium")
                    diff_idx = (
                        difficulty_options.index(saved_diff)
                        if saved_diff in difficulty_options
                        else 1
                    )
                    edit_difficulty = st.selectbox(
                        "Difficulty Level",
                        difficulty_options,
                        index=diff_idx,
                        key=f"edit_subject_difficulty_{index}"
                    )

                edit_recent_score = st.number_input(
                    "Recent Test / Exam Score (%)",
                    min_value=0.0,
                    max_value=100.0,
                    value=float(subject.get("recent_score", subject.get("score", 50.0))),
                    step=1.0,
                    key=f"edit_subject_recent_score_{index}"
                )

                save_col, cancel_col = st.columns(2)

                with save_col:
                    if st.button(
                        "💾 Save Changes",
                        key=f"save_edit_subject_{index}",
                        width="stretch"
                    ):
                        clean_edit_name = edit_name.strip()
                        if not clean_edit_name:
                            st.error("Please enter a subject name.")
                        elif any(
                            i != index
                            and s.get("name", "").strip().lower() == clean_edit_name.lower()
                            for i, s in enumerate(st.session_state.subjects)
                        ):
                            st.warning(
                                f"{clean_edit_name} already exists in your subjects."
                            )
                        else:
                            st.session_state.subjects[index] = {
                                "name": clean_edit_name,
                                "study_time": float(edit_study_time),
                                "score": float(edit_score),
                                "confidence": int(edit_confidence),
                                "difficulty": edit_difficulty,
                                "recent_score": float(edit_recent_score)
                            }
                            sync_current_user_data("subjects", st.session_state.subjects)
                            st.session_state.editing_subject_index = None
                            st.rerun()

                with cancel_col:
                    if st.button(
                        "❌ Cancel",
                        key=f"cancel_edit_subject_{index}",
                        width="stretch"
                    ):
                        st.session_state.editing_subject_index = None
                        st.rerun()
# =========================================================
# ACADEMIC ANALYSIS
# =========================================================

def academic_analysis():

    st.title("🧠 Academic Analysis")

    subjects = st.session_state.get(
        "subjects",
        []
    )

    if not subjects:

        st.info(
            "Add subjects first to generate your academic analysis."
        )

        return

    analyses = [analyze_subject(subject) for subject in subjects]

    avg_score = sum(a["score"] for a in analyses) / len(analyses)
    total_study_time = sum(a["study_time"] for a in analyses)
    high_priority_count = sum(1 for a in analyses if a["priority"] == "High")

    s_col1, s_col2, s_col3 = st.columns(3)
    with s_col1:
        st.metric("Average Current Score", f"{avg_score:.1f}%")
    with s_col2:
        st.metric("Total Daily Study Time", f"{total_study_time:.1f} hrs")
    with s_col3:
        st.metric("High-Priority Subjects", str(high_priority_count))

    st.markdown("---")

    for item in analyses:

        st.subheader(
            f"📘 {item['name']}"
        )

        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.metric(
                "Current Score",
                f"{item['score']:.1f}%"
            )

        with col2:
            delta_str = f"{item['delta']:+.1f}% ({item['trend']})"
            st.metric(
                "Recent Test Score",
                f"{item['recent_score']:.1f}%",
                delta=delta_str
            )

        with col3:
            st.metric(
                "Study Time & Difficulty",
                f"{item['study_time']:.1f} hrs/day",
                delta=f"{item['difficulty']} | Conf {item['confidence']}/10",
                delta_color="off"
            )

        with col4:
            st.metric(
                "Priority",
                item["priority"]
            )

        reason_summary = "; ".join(item["reasons"])

        if item["priority"] == "High":

            st.warning(
                f"⚠️ **{item['name']}** needs focused improvement — {reason_summary}."
            )

        elif item["priority"] == "Medium":

            st.info(
                f"📌 **{item['name']}** requires consistent practice — {reason_summary}."
            )

        else:

            st.success(
                f"✅ **{item['name']}** is currently performing well — {reason_summary}."
            )

        st.markdown("---")


# =========================================================
# STUDY PLAN
# =========================================================

def _recommended_subject_hours(analysis):
    base_time = analysis["study_time"]
    priority = analysis["priority"]
    score = analysis["score"]
    trend = analysis["trend"]

    if base_time <= 0.0:
        if priority == "High":
            return 1.5
        if priority == "Medium":
            return 1.0
        return 0.5

    extra = 0.0
    if priority == "High":
        extra = 1.5 if (score < 50 or trend == "Declining") else 1.0
    elif priority == "Medium":
        extra = 0.5

    return round(base_time + extra, 1)


def study_plan():

    st.title("📅 Personalized Study Plan")

    if st.session_state.pop("study_plan_saved_success", False):
        st.success("✅ Planned study hours saved to your subjects!")

    subjects = st.session_state.get(
        "subjects",
        []
    )

    if not subjects:

        st.info(
            "Add subjects to generate your study plan."
        )

        return

    st.subheader(
        "Today's Recommended Plan"
    )

    planned_entries = []
    total_recommended = 0.0
    total_planned = 0.0

    if "study_plan_last_rec" not in st.session_state:
        st.session_state.study_plan_last_rec = {}

    for index, subject in enumerate(subjects):

        analysis = analyze_subject(subject)
        rec_hours = _recommended_subject_hours(analysis)
        total_recommended += rec_hours

        plan_key = f"study_plan_hours_{index}"
        if st.session_state.study_plan_last_rec.get(index) != rec_hours:
            st.session_state[plan_key] = float(rec_hours)
            st.session_state.study_plan_last_rec[index] = rec_hours

        col1, col2 = st.columns([3, 1])

        with col1:
            reason_note = "; ".join(analysis["reasons"])
            st.info(
                f"📘 **{analysis['name']}** ({analysis['priority']} Priority, {analysis['trend']}) → "
                f"Recommended: **{rec_hours:.1f} hrs/day** "
                f"(Current: {analysis['study_time']:.1f} hrs/day)\n\n"
                f"Factors: {reason_note}."
            )

        with col2:
            planned_val = st.number_input(
                "Planned (hrs/day)",
                min_value=0.0,
                max_value=24.0,
                step=0.5,
                key=plan_key
            )

        total_planned += float(planned_val)
        planned_entries.append((index, float(planned_val)))

    st.markdown("---")

    t_col1, t_col2 = st.columns(2)
    with t_col1:
        st.metric("Total Recommended Daily Hours", f"{total_recommended:.1f} hrs/day")
    with t_col2:
        st.metric("Total Planned Daily Hours", f"{total_planned:.1f} hrs/day")

    if total_planned > 12.0 or total_recommended > 12.0:
        st.warning(
            "⚠️ Your total daily study hours exceed 12 hours/day. "
            "Consider balancing or adjusting planned hours above to avoid fatigue; "
            "individual subject recommendations have not been silently reduced."
        )

    if st.button(
        "💾 Save Planned Hours to Subjects",
        width="stretch",
        key="save_study_plan_hours_btn"
    ):
        for index, planned_val in planned_entries:
            st.session_state.subjects[index]["study_time"] = planned_val
        sync_current_user_data("subjects", st.session_state.subjects)
        st.session_state.study_plan_saved_success = True
        st.rerun()

    st.caption(
        "💡 Subject records remain unchanged unless you click 'Save Planned Hours to Subjects'."
    )


# =========================================================
# PERFORMANCE PREDICTION
# =========================================================

def performance_prediction():

    st.title("📊 Performance Prediction")

    st.write(
        "Enter the academic and routine information "
        "used by the existing trained ML model."
    )

    st.markdown("---")

    col1, col2 = st.columns(2)

    with col1:

        study_hours = st.slider(
            "📘 Study Hours per Day",
            0.0,
            12.0,
            2.0,
            key="pred_study_hours"
        )

        attendance = st.slider(
            "📅 Attendance (%)",
            0.0,
            100.0,
            80.0,
            key="pred_attendance"
        )

    with col2:

        sleep_hours = st.slider(
            "😴 Sleep Hours",
            0.0,
            12.0,
            7.0,
            key="pred_sleep_hours"
        )

        part_time_job = st.radio(
            "💼 Part-Time Job",
            ["No", "Yes"],
            key="pred_part_time_job"
        )

    st.markdown("---")

    if st.button(
        "🚀 Predict Exam Score",
        width="stretch"
    ):

        try:

            from Model.model_loader import load_model
            from Utils.preprocess import prepare_input

            model = load_model()

            input_data = prepare_input(
                study_hours,
                attendance,
                sleep_hours,
                part_time_job
            )

            raw_prediction = model.predict(
                input_data
            )[0]

            prediction = round(
                float(max(0, min(100, raw_prediction))),
                2
            )

            category = get_performance_category(prediction)

            saved_record = save_prediction(
                predicted_score=prediction,
                study_hours=study_hours,
                attendance=attendance,
                sleep_hours=sleep_hours,
                part_time_job=part_time_job,
                performance_level=category,
            )

            prediction_inputs = {
                "Study Hours": saved_record["study_hours"],
                "Attendance": saved_record["attendance"],
                "Sleep Hours": saved_record["sleep_hours"],
                "Part-Time Job": saved_record["part_time_job"],
            }

            st.session_state.prediction = saved_record["score"]
            st.session_state.prediction_inputs = prediction_inputs

            sync_current_user_data("prediction", saved_record["score"])
            sync_current_user_data("prediction_inputs", prediction_inputs)
            sync_current_user_data(
                "prediction_history",
                st.session_state.prediction_history
            )

            st.success(
                f"🎯 Predicted Exam Score: "
                f"{prediction:.2f}/100"
            )

            if category == "Strong":

                st.success(
                    "Performance Level: Strong"
                )

            elif category == "Moderate":

                st.warning(
                    "Performance Level: Moderate"
                )

            else:

                st.error(
                    "Performance Level: Needs Improvement"
                )

        except Exception as e:

            st.error(
                f"Prediction error: {e}"
            )


# =========================================================
# RESULTS
# =========================================================

def results_page():

    st.title("📈 Performance Results")

    history = get_prediction_history()
    latest = get_latest_prediction()
    previous = get_previous_prediction()

    if latest is not None:
        prediction = float(latest["score"])
        inputs = {
            "Study Hours": latest.get("study_hours", 0.0),
            "Attendance": latest.get("attendance", 0.0),
            "Sleep Hours": latest.get("sleep_hours", 0.0),
            "Part-Time Job": latest.get("part_time_job", "No"),
        }
        latest_date = latest.get("date", "")
        latest_id = latest.get("id", "")
        performance_level = latest.get(
            "performance_level",
            get_performance_category(prediction),
        )
    else:
        prediction = st.session_state.get("prediction")
        inputs = st.session_state.get("prediction_inputs", {})
        latest_date = ""
        latest_id = ""
        performance_level = (
            get_performance_category(prediction)
            if prediction is not None
            else None
        )

    if prediction is None:

        st.info(
            "Complete a performance prediction first."
        )

        return

    # ---------------------------------------------------------
    # LATEST PREDICTED SCORE
    # ---------------------------------------------------------

    st.subheader("🎯 Latest Predicted Exam Score")

    score_delta = None
    if previous is not None:
        diff = round(prediction - float(previous["score"]), 2)
        score_delta = f"{diff:+.2f} vs previous prediction"

    st.metric(
        "Model-Predicted Score (Estimate)",
        f"{prediction:.2f} / 100",
        delta=score_delta,
        delta_color="off"
    )

    st.progress(max(0.0, min(1.0, prediction / 100.0)))

    if latest_id or latest_date:
        st.caption(
            f"Prediction ID: `{latest_id}` | Recorded: {latest_date} | "
            "Note: This is a statistical model estimate based on your inputs, not an actual exam score."
        )

    if performance_level == "Strong":
        st.success("📗 Predicted Performance Category: Strong")
    elif performance_level == "Moderate":
        st.warning("📙 Predicted Performance Category: Moderate")
    else:
        st.error("📕 Predicted Performance Category: Needs Improvement")

    # ---------------------------------------------------------
    # PREVIOUS PREDICTION COMPARISON
    # ---------------------------------------------------------

    st.markdown("---")
    st.subheader("🔄 Comparison with Previous Prediction")

    if previous is not None:
        prev_score = float(previous["score"])
        score_diff = round(prediction - prev_score, 2)

        c1, c2, c3 = st.columns(3)
        with c1:
            st.metric("Previous Predicted Score", f"{prev_score:.2f} / 100")
        with c2:
            st.metric("Latest Predicted Score", f"{prediction:.2f} / 100")
        with c3:
            st.metric("Difference in Predictions", f"{score_diff:+.2f} pts")

        st.caption(
            "A change between predicted scores reflects differences in the input values provided "
            "and does not by itself prove actual academic improvement."
        )
    else:
        st.info(
            "No previous prediction available for comparison yet. "
            "Run another prediction to compare changes across runs."
        )

    # ---------------------------------------------------------
    # OVERALL SUMMARY & INPUT-BASED RECOMMENDATIONS
    # ---------------------------------------------------------

    if inputs:
        study_hours = float(inputs.get("Study Hours", 0.0))
        attendance = float(inputs.get("Attendance", 0.0))
        sleep_hours = float(inputs.get("Sleep Hours", 0.0))
        part_time_job = inputs.get("Part-Time Job", "No")

        st.markdown("---")
        st.subheader("📝 Overall Prediction Summary")

        if prediction >= 75:
            overall_text = (
                f"Based on the inputs provided, the ML model estimates an exam score of "
                f"**{prediction:.2f}/100**. The entered routine reflects strong study and "
                f"attendance habits. Continue maintaining your schedule and focus on targeted revision."
            )
        elif prediction >= 50:
            overall_text = (
                f"Based on the inputs provided, the ML model estimates an exam score of "
                f"**{prediction:.2f}/100**. This falls in a moderate range, suggesting room "
                f"to strengthen consistency in study hours, class attendance, and rest."
            )
        else:
            overall_text = (
                f"Based on the inputs provided, the ML model estimates an exam score of "
                f"**{prediction:.2f}/100**. Focusing on increasing daily study time and "
                f"attendance while maintaining regular sleep may support stronger preparation."
            )

        st.write(overall_text)

        st.markdown("---")
        st.subheader("💡 Input-Based Recommendations")

        recommendations = []

        if study_hours < 3:
            recommendations.append(
                "📘 **Increase study time:** Your entered study hours are relatively low. "
                "Try gradually increasing focused daily study sessions."
            )
        elif study_hours < 5:
            recommendations.append(
                "📘 **Improve study consistency:** You have a moderate study routine; "
                "targeted practice can further strengthen preparation."
            )
        else:
            recommendations.append(
                "📘 **Maintain your study routine:** Your study hours reflect a consistent "
                "schedule. Prioritize active recall and revision quality."
            )

        if attendance < 75:
            recommendations.append(
                "📅 **Improve attendance:** Attendance below 75% can create gaps in coursework. "
                "Attending classes regularly helps keep pace with lectures."
            )
        elif attendance < 85:
            recommendations.append(
                "📅 **Strengthen attendance:** Attendance is reasonable, though higher consistency "
                "can improve continuity with class topics."
            )
        else:
            recommendations.append(
                "📅 **Maintain attendance:** Strong attendance supports consistent coursework engagement."
            )

        if sleep_hours < 6:
            recommendations.append(
                "😴 **Prioritize sleep:** Sleep under 6 hours can reduce focus and retention."
            )
        elif sleep_hours < 7:
            recommendations.append(
                "😴 **Improve sleep consistency:** Aiming for slightly longer, regular sleep "
                "can support daily concentration."
            )
        else:
            recommendations.append(
                "😴 **Maintain sleep routine:** Your reported sleep duration supports steady focus."
            )

        if part_time_job == "Yes":
            recommendations.append(
                "💼 **Balance work and academics:** With a part-time job, protect dedicated "
                "daily study blocks on your calendar."
            )
        else:
            recommendations.append(
                "💼 **Structured time management:** Use your available non-work hours for "
                "balanced study, revision, and rest."
            )

        for rec in recommendations:
            st.info(rec)

        st.markdown("---")
        st.subheader("📊 Prediction Input Visualization")

        in_c1, in_c2, in_c3, in_c4 = st.columns(4)
        with in_c1:
            st.metric("Study Hours", f"{study_hours:.1f} hrs/day")
        with in_c2:
            st.metric("Attendance", f"{attendance:.1f}%")
        with in_c3:
            st.metric("Sleep Hours", f"{sleep_hours:.1f} hrs/day")
        with in_c4:
            st.metric("Part-Time Job", part_time_job)

        input_df = pd.DataFrame({
            "Feature": [
                "Study Hours (hrs/day)",
                "Attendance (÷10 %)",
                "Sleep Hours (hrs/day)",
            ],
            "Value": [
                study_hours,
                attendance / 10.0,
                sleep_hours,
            ],
        })
        st.bar_chart(input_df.set_index("Feature"))

    # ---------------------------------------------------------
    # SUBJECT-LEVEL RECOMMENDATIONS
    # ---------------------------------------------------------

    st.markdown("---")
    st.subheader("📚 Subject-Level Recommendations")

    subjects = st.session_state.get(
        "subjects",
        []
    )

    if subjects:

        for subject in subjects:

            subj_name = subject.get("name", "Subject")
            subj_score = float(subject.get("score", 0.0))

            if subj_score < 50:

                st.warning(
                    f"📘 **{subj_name}**: "
                    "Increase practice time and focus "
                    "on understanding core concepts."
                )

            elif subj_score < 70:

                st.info(
                    f"📘 **{subj_name}**: "
                    "Maintain consistency and increase "
                    "problem-solving practice."
                )

            else:

                st.success(
                    f"📘 **{subj_name}**: "
                    "Performance is currently strong. "
                    "Focus on revision and consistency."
                )

    else:

        st.info(
            "Add subject information to receive "
            "subject-specific recommendations."
        )

    # ---------------------------------------------------------
    # PREDICTION HISTORY & TREND
    # ---------------------------------------------------------

    st.markdown("---")
    st.subheader("🕒 Prediction History (Latest 4 Records)")

    if not history:
        st.info(
            "No prediction history recorded yet. "
            "Each completed prediction will appear here."
        )
    else:
        history_rows = [
            {
                "ID": rec.get("id", ""),
                "Timestamp": rec.get("date", ""),
                "Predicted Score": rec.get("score", 0.0),
                "Category": rec.get("performance_level", ""),
                "Study Hours": rec.get("study_hours", 0.0),
                "Attendance (%)": rec.get("attendance", 0.0),
                "Sleep Hours": rec.get("sleep_hours", 0.0),
                "Part-Time Job": rec.get("part_time_job", "No"),
            }
            for rec in history
        ]
        history_df = pd.DataFrame(history_rows)
        st.dataframe(history_df, width="stretch", hide_index=True)

        st.subheader("📉 Predicted Score Trend")

        if len(history) >= 2:
            trend_df = pd.DataFrame({
                "Run": [
                    f"#{idx + 1} ({rec.get('id', '')})"
                    for idx, rec in enumerate(history)
                ],
                "Predicted Score": [
                    float(rec.get("score", 0.0))
                    for rec in history
                ],
            })
            st.line_chart(trend_df.set_index("Run"))
            st.caption(
                "Chart shows model-predicted scores across your saved runs, not actual exam scores."
            )
        else:
            st.info(
                "At least 2 saved predictions are required to display a trend chart."
            )

    # ---------------------------------------------------------
    # MODEL INFORMATION
    # ---------------------------------------------------------

    st.markdown("---")
    st.subheader("🤖 Model Information")

    st.info(
        """
        **Learning Type:** Supervised Learning (Regression)

        **Models Compared During Development:**
        - Linear Regression
        - Decision Tree Regressor
        - Random Forest Regressor

        **Model Selection:** GridSearchCV (evaluated via RMSE and R² Score on test data;
        model metrics summarize dataset fit and are not individual prediction confidence scores).
        """
    )


# =========================================================
# ABOUT
# =========================================================

def about_page():

    st.title("ℹ️ About the Project")

    st.subheader(
        "Student Performance Monitor"
    )

    st.write(
        """
        The Student Performance Monitor is a Streamlit-based
        academic analysis application designed to combine
        machine learning-based performance prediction with
        personalized academic recommendations.

        The existing machine learning model predicts an
        expected examination score using its trained input
        features.

        A separate academic recommendation layer analyzes
        subject-level information such as marks, study time,
        confidence and difficulty to generate personalized
        study recommendations.
        """
    )

    st.markdown("---")

    st.subheader(
        "🧠 Application Workflow"
    )

    st.write(
        """
        Student Login
        ↓
        Student Profile
        ↓
        Education Information
        ↓
        Subject Information
        ↓
        Academic Analysis
        ↓
        Personalized Study Recommendations
        ↓
        Existing ML Performance Prediction
        ↓
        Results
        """
    )


# =========================================================
# MAIN APPLICATION
# =========================================================

if not st.session_state.logged_in:

    login_page()

else:

    navigation()

    page = st.session_state.page

    if page == "🏠 Dashboard":
        dashboard()

    elif page == "👤 Profile":
        profile_page()

    elif page == "🎓 Education":
        education_page()

    elif page == "📚 Subjects":
        subjects_page()

    elif page == "🧠 Academic Analysis":
        academic_analysis()

    elif page == "📅 Study Plan":
        study_plan()

    elif page == "📊 Performance Prediction":
        performance_prediction()

    elif page == "📈 Results":
        results_page()

    elif page == "ℹ️ About":
        about_page()