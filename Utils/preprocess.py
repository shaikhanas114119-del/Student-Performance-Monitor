import math
import pandas as pd

FEATURE_COLUMNS = [
    "attendance_percentage",
    "study_hours_per_day",
    "sleep_hours",
    "part_time_job",
]

_PART_TIME_JOB_MAP = {
    "No": 0,
    "Yes": 1,
}


def _validate_numeric(value, field_name, min_value, max_value):
    if value is None or isinstance(value, bool):
        raise ValueError(f"{field_name} must be a valid number.")
    try:
        numeric_value = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field_name} must be a valid number.") from exc
    if not math.isfinite(numeric_value):
        raise ValueError(f"{field_name} must be a finite number.")
    if numeric_value < min_value or numeric_value > max_value:
        raise ValueError(
            f"{field_name} must be between {min_value} and {max_value}."
        )
    return numeric_value


def prepare_input(
    study_hours,
    attendance,
    sleep_hours,
    part_time_job,
):
    """Validate and format prediction inputs into a 1-row DataFrame."""
    validated_study_hours = _validate_numeric(
        study_hours, "study_hours", 0.0, 24.0
    )
    validated_attendance = _validate_numeric(
        attendance, "attendance", 0.0, 100.0
    )
    validated_sleep_hours = _validate_numeric(
        sleep_hours, "sleep_hours", 0.0, 24.0
    )

    if not isinstance(part_time_job, str) or part_time_job not in _PART_TIME_JOB_MAP:
        raise ValueError(
            "part_time_job must be explicitly 'Yes' or 'No'."
        )

    ptj = _PART_TIME_JOB_MAP[part_time_job]

    return pd.DataFrame(
        [[
            validated_attendance,
            validated_study_hours,
            validated_sleep_hours,
            ptj,
        ]],
        columns=FEATURE_COLUMNS,
    )