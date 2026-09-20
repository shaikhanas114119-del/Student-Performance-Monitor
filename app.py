import streamlit as st
import pandas as pd
import warnings
from Model.model_loader import load_model
from Utils.preprocess import prepare_input

warnings.filterwarnings("ignore")

# -----------------------------
# Page Configuration
# -----------------------------
st.set_page_config(
    page_title="Student Performance Monitor",
    page_icon="🎓",
    layout="wide"
)

# -----------------------------
# Session State
# -----------------------------
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if "student" not in st.session_state:
    st.session_state.student = {}


# -----------------------------
# LOGIN PAGE
# -----------------------------
def login_page():

    st.markdown(
        """
        <div style="text-align:center; padding-top:60px;">
            <h1 style="color:#4CAF50;">🎓 Student Performance Monitor</h1>
            <p style="font-size:20px; color:#777;">
                Student Performance Prediction System
            </p>
        </div>
        """,
        unsafe_allow_html=True
    )

    st.markdown("---")

    col1, col2, col3 = st.columns([1, 2, 1])

    with col2:

        st.subheader("👨‍🎓 Student Login")

        name = st.text_input(
            "Student Name",
            placeholder="Enter your name"
        )

        standard = st.text_input(
            "Standard",
            placeholder="e.g. 3"
        )

        division = st.text_input(
            "Division",
            placeholder="e.g. A"
        )

        roll_no = st.text_input(
            "Roll Number",
            placeholder="Enter roll number"
        )

        if st.button(
            "Continue →",
            use_container_width=True
        ):

            if not name or not standard or not division or not roll_no:

                st.error("Please fill in all student details.")

            else:

                st.session_state.student = {
                    "name": name,
                    "standard": standard,
                    "division": division,
                    "roll_no": roll_no
                }

                st.session_state.logged_in = True

                st.rerun()


# -----------------------------
# DASHBOARD PAGE
# -----------------------------
def dashboard_page():

    student = st.session_state.student

    st.title("🎓 Student Performance Monitor")

    st.write(
        f"Welcome, **{student['name']}** 👋"
    )

    st.markdown("---")

    # Student Information
    st.subheader("👨‍🎓 Student Information")

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric(
            "Student",
            student["name"]
        )

    with col2:
        st.metric(
            "Standard",
            student["standard"]
        )

    with col3:
        st.metric(
            "Division",
            student["division"]
        )

    with col4:
        st.metric(
            "Roll No.",
            student["roll_no"]
        )

    st.markdown("---")

    st.subheader("📊 Performance Analysis")

    st.write(
        "Enter your academic and lifestyle information "
        "to predict your expected examination score."
    )

    if st.button(
        "🚀 Check My Performance",
        use_container_width=True
    ):

        st.session_state.page = "prediction"
        st.rerun()


# -----------------------------
# PREDICTION PAGE
# -----------------------------
def prediction_page():

    st.title("📊 Performance Prediction")

    st.write(
        "Enter the student's current academic information."
    )

    col1, col2 = st.columns(2)

    with col1:

        study_hours = st.slider(
            "📘 Study Hours per Day",
            0.0,
            12.0,
            2.0
        )

        attendance = st.slider(
            "📅 Attendance (%)",
            0.0,
            100.0,
            80.0
        )

    with col2:

        sleep_hours = st.slider(
            "😴 Sleep Hours",
            0.0,
            12.0,
            7.0
        )

        part_time_job = st.radio(
            "💼 Part-Time Job",
            ["No", "Yes"]
        )

    st.markdown("---")

    if st.button(
        "🚀 Predict Exam Score",
        use_container_width=True
    ):

        try:

            # NOTE:
            # This assumes the preprocessing function
            # has also been updated to remove mental health.

            input_data = prepare_input(
                study_hours,
                attendance,
                sleep_hours,
                part_time_job
            )

            model = load_model()

            raw_prediction = model.predict(input_data)[0]

            prediction = max(
                0,
                min(100, raw_prediction)
            )

            st.session_state.prediction = prediction
            st.session_state.prediction_inputs = {
                "Study Hours": study_hours,
                "Attendance": attendance,
                "Sleep Hours": sleep_hours,
                "Part-Time Job": part_time_job
            }

            st.session_state.page = "result"

            st.rerun()

        except Exception as e:

            st.error(
                "Prediction could not be generated."
            )

            st.code(str(e))


# -----------------------------
# RESULT PAGE
# -----------------------------
def result_page():

    prediction = st.session_state.prediction
    inputs = st.session_state.prediction_inputs

    st.title("📈 Performance Result")

    st.markdown("---")

    # -----------------------------
    # Predicted Score
    # -----------------------------

    st.subheader("🎯 Predicted Exam Score")

    st.metric(
        "Expected Score",
        f"{prediction:.2f} / 100"
    )

    st.progress(int(prediction))

    # -----------------------------
    # Performance Level
    # -----------------------------

    if prediction >= 75:
        performance_level = "Strong"
        st.success("📗 Predicted performance: Strong")

    elif prediction >= 50:
        performance_level = "Moderate"
        st.warning("📙 Predicted performance: Moderate")

    else:
        performance_level = "Needs Improvement"
        st.error("📕 Predicted performance: Needs Improvement")

    # -----------------------------
    # Personalized Recommendations
    # -----------------------------

    st.markdown("---")

    st.subheader("💡 Performance Analysis & Recommendations")

    recommendations = []

    study_hours = inputs["Study Hours"]
    attendance = inputs["Attendance"]
    sleep_hours = inputs["Sleep Hours"]
    part_time_job = inputs["Part-Time Job"]

    # Study recommendation
    if study_hours < 3:
        recommendations.append(
            "📘 **Increase study time:** "
            "Your current study hours are relatively low. "
            "Try gradually increasing your focused study time "
            "and maintain a consistent daily schedule."
        )

    elif study_hours < 5:
        recommendations.append(
            "📘 **Improve study consistency:** "
            "You have a reasonable study routine, but increasing "
            "focused study time slightly may help strengthen your preparation."
        )

    else:
        recommendations.append(
            "📘 **Maintain your study routine:** "
            "Your study hours indicate a consistent preparation pattern. "
            "Focus on quality and effectiveness rather than simply increasing hours."
        )

    # Attendance recommendation
    if attendance < 75:
        recommendations.append(
            "📅 **Improve attendance:** "
            "Your attendance is below 75%. Regularly attending classes "
            "can help you stay updated with lectures, assignments and important topics."
        )

    elif attendance < 85:
        recommendations.append(
            "📅 **Work on attendance:** "
            "Your attendance is reasonable, but improving consistency "
            "could help you stay better connected with coursework."
        )

    else:
        recommendations.append(
            "📅 **Maintain your attendance:** "
            "Your attendance is strong. Continue maintaining regular participation in classes."
        )

    # Sleep recommendation
    if sleep_hours < 6:
        recommendations.append(
            "😴 **Improve sleep:** "
            "Your reported sleep duration is relatively low. "
            "Maintaining a more consistent sleep routine may help support "
            "focus and daily study consistency."
        )

    elif sleep_hours < 7:
        recommendations.append(
            "😴 **Improve sleep consistency:** "
            "Consider maintaining a slightly longer and more regular sleep schedule."
        )

    else:
        recommendations.append(
            "😴 **Maintain your sleep routine:** "
            "Your reported sleep duration is adequate for the information "
            "being considered by this application."
        )

    # Part-time job recommendation
    if part_time_job == "Yes":

        recommendations.append(
            "💼 **Balance work and academics:** "
            "Since you have a part-time job, try to maintain a structured "
            "schedule so that work commitments do not reduce your study time."
        )

    else:

        recommendations.append(
            "💼 **Time management:** "
            "Since you do not have a part-time job, use your available time "
            "effectively for study, revision and other academic activities."
        )

    # Display recommendations
    for recommendation in recommendations:

        st.info(recommendation)

    # -----------------------------
    # Overall Paragraph
    # -----------------------------

    st.markdown("---")

    st.subheader("📝 Overall Prediction")

    if prediction >= 75:

        overall_text = (
            f"Based on the information provided, the model predicts an "
            f"exam score of **{prediction:.2f}/100**. Your current inputs "
            f"indicate a relatively strong performance pattern. Continue "
            f"maintaining your attendance, study routine and healthy sleep "
            f"schedule. Small improvements in any weaker area may further "
            f"support your academic preparation."
        )

    elif prediction >= 50:

        overall_text = (
            f"Based on the information provided, the model predicts an "
            f"exam score of **{prediction:.2f}/100**. Your current performance "
            f"pattern is moderate, so there is room for improvement. Focus "
            f"particularly on the areas highlighted above and maintain a "
            f"consistent study schedule. Improving attendance, study habits "
            f"and daily routine can help strengthen your preparation."
        )

    else:

        overall_text = (
            f"Based on the information provided, the model predicts an "
            f"exam score of **{prediction:.2f}/100**. The prediction suggests "
            f"that there are several areas where your academic routine could "
            f"be strengthened. Focus on improving the specific areas "
            f"highlighted above, especially study consistency and attendance, "
            f"while maintaining a regular sleep schedule."
        )

    st.write(overall_text)

    # -----------------------------
    # Input Visualization
    # -----------------------------

    st.markdown("---")

    st.subheader("📊 Input Feature Visualization")

    df = pd.DataFrame({
        "Feature": [
            "Study Hours",
            "Attendance",
            "Sleep Hours"
        ],
        "Value": [
            study_hours,
            attendance / 10,
            sleep_hours
        ]
    })

    st.bar_chart(
        df.set_index("Feature")
    )

    # -----------------------------
    # Model Information
    # -----------------------------

    st.markdown("---")

    st.subheader("🤖 Model Information")

    st.info(
        """
        **Learning Type:** Supervised Learning

        **Models Compared:**
        - Linear Regression
        - Decision Tree
        - Random Forest

        **Model Selection:** GridSearchCV

        **Evaluation Metrics:**
        - RMSE
        - R² Score
        """
    )

# -----------------------------
# ABOUT PAGE
# -----------------------------
def about_page():

    st.title("ℹ️ About the Project")

    st.write(
        """
        ### Student Performance Monitor

        This project uses Machine Learning to predict a student's
        expected examination score based on selected academic and
        lifestyle-related features.

        The system demonstrates the application of supervised
        learning, model comparison and hyperparameter tuning.
        """
    )

    st.markdown("---")

    st.subheader("🧠 Machine Learning Workflow")

    st.write(
        """
        Student Input
        ↓
        Data Preprocessing
        ↓
        Machine Learning Models
        ↓
        Model Selection
        ↓
        Exam Score Prediction
        ↓
        Performance Analysis
        """
    )


# -----------------------------
# MAIN APPLICATION
# -----------------------------

if not st.session_state.logged_in:

    login_page()

else:

    if "page" not in st.session_state:
        st.session_state.page = "dashboard"

    # Sidebar
    with st.sidebar:

        st.title("🎓 Student Monitor")

        st.markdown(
            f"**{st.session_state.student['name']}**"
        )

        st.markdown("---")

        if st.button("🏠 Dashboard"):
            st.session_state.page = "dashboard"
            st.rerun()

        if st.button("📊 Performance Prediction"):
            st.session_state.page = "prediction"
            st.rerun()

        if st.button("📈 Results"):
            if "prediction" in st.session_state:
                st.session_state.page = "result"
                st.rerun()
            else:
                st.warning(
                    "Please make a prediction first."
                )

        if st.button("ℹ️ About"):
            st.session_state.page = "about"
            st.rerun()

        st.markdown("---")

        if st.button("🚪 Logout"):
            st.session_state.clear()
            st.rerun()

    # Page routing
    if st.session_state.page == "dashboard":

        dashboard_page()

    elif st.session_state.page == "prediction":

        prediction_page()

    elif st.session_state.page == "result":

        result_page()

    elif st.session_state.page == "about":

        about_page()