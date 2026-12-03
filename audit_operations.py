# I rerun the omission check from saved scores so I don't have to refit the models.
# The robot has already done enough laps.
"""Check each task again after leaving out one motion."""
from wearlab.audit import run_audit

if __name__ == '__main__':
    result = run_audit()
    print(f"Checked {len(result['rows'])} task/method/calibration combinations and saved operation_audit.csv/json")
