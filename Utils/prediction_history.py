import uuid
import streamlit as st
from datetime import datetime


MAX_HISTORY = 4


def get_performance_category(predicted_score):
    score = float(predicted_score)
    if score >= 75:
        return "Strong"
    if score >= 50:
        return "Moderate"
    return "Needs Improvement"


def initialize_prediction_history():
    if "prediction_history" not in st.session_state:
        st.session_state.prediction_history = []


def save_prediction(
    predicted_score,
    study_hours,
    attendance,
    sleep_hours,
    part_time_job,
    performance_level=None,
):
    score_val = round(float(predicted_score), 2)
    category = performance_level or get_performance_category(score_val)

    prediction = {
        "id": uuid.uuid4().hex[:8],
        "date": datetime.now().strftime("%d %B %Y, %I:%M:%S %p"),
        "score": score_val,
        "performance_level": category,
        "study_hours": round(float(study_hours), 2),
        "attendance": round(float(attendance), 2),
        "sleep_hours": round(float(sleep_hours), 2),
        "part_time_job": part_time_job,
    }

    if "prediction_history" not in st.session_state:
        st.session_state.prediction_history = []

    st.session_state.prediction_history.append(prediction)

    # Keep ONLY latest 4 predictions
    st.session_state.prediction_history = (
        st.session_state.prediction_history[-MAX_HISTORY:]
    )

    return prediction


def get_prediction_history():
    return st.session_state.get("prediction_history", [])


def get_previous_prediction():
    history = get_prediction_history()

    if len(history) < 2:
        return None

    return history[-2]


def get_latest_prediction():
    history = get_prediction_history()

    if not history:
        return None

    return history[-1]

