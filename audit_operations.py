"""Check each task again after leaving out one motion."""
from wearlab.audit import run_audit

if __name__ == '__main__':
    result = run_audit()
    print(f"Checked {len(result['rows'])} task/method/calibration combinations and saved operation_audit.csv/json")
