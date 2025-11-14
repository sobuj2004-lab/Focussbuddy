import pandas as pd
import os
from datetime import datetime

LOG_FILE = "focus_log.csv"

def log_focus(status):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    if os.path.exists(LOG_FILE) and os.path.getsize(LOG_FILE) > 0:
        df = pd.read_csv(LOG_FILE)
    else:
        df = pd.DataFrame(columns=["Time", "Status"])

    new_data = {"Time": now, "Status": status}
    df = pd.concat([df, pd.DataFrame([new_data])], ignore_index=True)
    df.to_csv(LOG_FILE, index=False)
