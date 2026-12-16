# Student Performance Monitor (ML Exam Score Predictor)

## Overview

Student Performance Monitor is a Streamlit-based academic tracking and machine learning prediction application. It combines student profile, education, and subject management with rule-based academic analysis, a personalized study plan, and a 4-feature machine learning regression model that estimates examination scores (`exam_score`, 0–100) from study and lifestyle inputs.

---

## Application Features

- **Session Authentication:** Student login and account registration stored in `st.session_state` (with a built-in demo account: `student` / `1234`).
- **Student Profile & Education Tracking:** Editable personal profile and level-specific education details for `10th`, `11th`, `12th`, `Diploma`, and `Degree`.
- **Subject Management:** Add, edit, and delete subjects with study time, current score, recent test score, confidence, and difficulty, plus optional subject presets from `Data/academic_config.py`.
- **Academic Analysis & Study Plan:** Priority evaluation (`High`, `Medium`, `Low`) using score, recent test trend, study hours, confidence, and difficulty, paired with an adjustable daily study plan.
- **ML Performance Prediction & Results:** Predicts expected exam score using the trained regression model, stores up to the 4 latest predictions per user in session history, compares against the previous prediction, and visualizes inputs and score trends.
- **Integrated Dashboard:** Summarizes student info, education details, academic overview, up to 3 high-priority subjects, latest ML prediction, recent prediction history, and quick navigation.

---

## Machine Learning Pipeline

- **Dataset:** `Data/student_habits_performance.csv` (1,000 student records)
- **Target Variable:** `exam_score` (0–100)
- **Input Features (exact model order):**
  1. `attendance_percentage` (0–100)
  2. `study_hours_per_day` (0–24)
  3. `sleep_hours` (0–24)
  4. `part_time_job` (`Yes` → `1`, `No` → `0`)
- **Models Compared (`GridSearchCV`, 80/20 split, `random_state=42`):**

| Model             | R² Score | RMSE   |
| ----------------- | -------- | ------ |
| Linear Regression | 0.6542   | 9.4173 |
| Random Forest     | 0.6458   | 9.5306 |
| Decision Tree     | 0.6212   | 9.8563 |

**Linear Regression** achieved the highest R² (`0.6542`) and lowest RMSE (`9.4173`) on the 4-feature evaluation split and is saved in `best_model.pkl`.

> **Note:** Predicted scores are statistical model estimates based on the four input features above and do not represent actual examination grades. Model R² and RMSE describe overall dataset fit rather than individual prediction confidence.

---

## Project Structure

```text
Student-Performance-Predictor-using-ML/
├── app.py                              # Main Streamlit application
├── best_model.pkl                      # Pre-trained 4-feature LinearRegression model
├── requirements.txt                    # Pinned Python dependencies
├── Data/
│   ├── academic_config.py              # Level/stream and optional subject presets
│   └── student_habits_performance.csv  # Training/evaluation dataset
├── Model/
│   ├── model_loader.py                 # Project-root-relative model loader
│   └── train.py                        # 4-feature training & GridSearchCV script
├── Utils/
│   ├── prediction_history.py           # Session prediction history helper (max 4)
│   └── preprocess.py                   # Input validation & DataFrame formatter
└── Notebook/
    └── Notebook.ipynb                  # Exploratory analysis notebook
```

---

## How to Run the Project

### 1. Clone the Repository

```bash
git clone https://github.com/your-username/Student-Performance-Predictor-using-ML.git
cd Student-Performance-Predictor-using-ML
```

### 2. Create/Activate a Virtual Environment & Install Dependencies

```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Run the Streamlit App

`best_model.pkl` is already included in the repository root, so you can launch the app directly:

```bash
streamlit run app.py
```

*(Optional)* To retrain and evaluate the 4-feature models from `Data/student_habits_performance.csv`:

```bash
python Model/train.py
```

---

## Current Limitations

<<<<<<< HEAD
* Predicted Exam Score (0–100)
* Input Feature Visualization
* Score Progress Indicator

---

##  Important Note

The order of input features must match the training data format to ensure accurate predictions.

---

##  Key Learnings

* End-to-end Machine Learning pipeline
* Model comparison and evaluation
* Hyperparameter tuning using GridSearchCV
* Debugging real-world ML issues (feature order mismatch)
* Building interactive ML apps using Streamlit

---

##  Future Improvements

* Add more features for improved accuracy
* Use advanced models like XGBoost
* Deploy on cloud platforms (Streamlit Cloud / AWS)
* Add explainability (SHAP / LIME)

---
## App Preview
<img width="953" height="902" alt="{251B6478-F795-4C7F-8A39-F3BE650AC407}" src="https://github.com/user-attachments/assets/96926872-3d22-4cc9-9851-ca4ea6bba7a9" />

---

## ⭐ If you like this project

Give it a ⭐ on GitHub!
=======
- **Session-Only Storage:** User accounts, profiles, education details, subjects, and prediction history are stored solely in Streamlit's in-memory `st.session_state`. Refreshing the browser tab or restarting the Streamlit server clears all session changes.
- **Model Scope:** Predictions rely strictly on the 4 numeric/encoded lifestyle and study features listed above (`attendance_percentage`, `study_hours_per_day`, `sleep_hours`, `part_time_job`).
>>>>>>> 3a122eb (Finalize student performance prediction system)
