import numpy as np


def prepare_input(
    study_hours,
    attendance,
    sleep_hours,
    part_time_job
):

    ptj = 1 if part_time_job == "Yes" else 0

    return np.array([
        [
            attendance,
            study_hours,
            sleep_hours,
            ptj
        ]
    ])