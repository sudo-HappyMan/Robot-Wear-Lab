from pathlib import Path
import os
import sys

PROJECT = Path(sys.executable).resolve().parent if getattr(sys, 'frozen', False) else Path(__file__).resolve().parents[1]
ROOT = Path(os.environ.get('ROBOT_WEAR_DATA') or PROJECT/'Robot-Wear-Data').resolve()
DT = 0.003555
OPERATIONS = ['1050','1051','1052','1053','1100','1101','1102','1103','2000','2100','2200','2300','2400','2500','3000','3100']
A = OPERATIONS[:4]
B = OPERATIONS[4:8]
C = OPERATIONS[8:14]
D = OPERATIONS[14:]
# I keep the train and test operation lists together so I can see which motions transfer.
# Task numbers are short. Explaining a mixed-up split is not.
TASKS = {
    '1': dict(train=A, test=A, name='Same layouts · half speed'),
    '2': dict(train=A, test=B, name='Transfer to full speed'),
    '3': dict(train=D, test=D, name='Same blended motions'),
    '4': dict(train=D, test=C, name='Blended → stopped motion'),
    '5': dict(train=A, test=C, name='Fixed → random stopped motion'),
    '6': dict(train=A, test=D, name='Fixed → random blended motion'),
    '7': dict(train=C+D, test=C+D, name='Mixed motion families'),
}
METHODS = {
    'torque': 'Torque magnitude',
    'isolation': 'Isolation forest',
    'residual': 'Mechanics-informed residual',
    'no_friction': 'Residual without friction terms',
}

def ensure_dirs():
    for name in ('downloads','metadata','cache','results'):
        (ROOT/name).mkdir(parents=True, exist_ok=True)

