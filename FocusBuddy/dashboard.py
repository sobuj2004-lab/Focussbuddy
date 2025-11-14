# dashboard.py
from flask import Flask, render_template, jsonify, request, send_file, Response
import pandas as pd
import os, io, time, json
from datetime import datetime, timedelta

app = Flask(__name__)
LOG_FILE = "reports/focus_log.csv"

def read_csv():
    if not os.path.exists(LOG_FILE) or os.path.getsize(LOG_FILE) == 0:
        return pd.DataFrame(columns=["Time","Status","User"])
    try:
        df = pd.read_csv(LOG_FILE)
    except Exception:
        return pd.DataFrame(columns=["Time","Status","User"])
    # Ensure columns
    if "Time" not in df.columns:
        df["Time"] = ""
    if "Status" not in df.columns:
        df["Status"] = ""
    if "User" not in df.columns:
        df["User"] = "unknown"
    # parse time
    try:
        df["Time_dt"] = pd.to_datetime(df["Time"], errors="coerce")
    except Exception:
        df["Time_dt"] = pd.to_datetime(df["Time"], errors="coerce")
    return df

@app.route("/")
def index():
    return render_template("dashboard.html")

@app.route("/api/users")
def api_users():
    """Return unique user list"""
    df = read_csv()
    users = sorted(df["User"].dropna().unique().tolist())
    return jsonify(users)

@app.route("/api/data")
def api_data():
    """
    params: user (optional), preset=today/week/all, start,end (ISO), live=1,n=200
    """
    df = read_csv()
    user = request.args.get("user")
    preset = request.args.get("preset","").lower()
    start = request.args.get("start")
    end = request.args.get("end")
    live = request.args.get("live")

    now = datetime.now()
    if preset == "today":
        s = now.replace(hour=0, minute=0, second=0, microsecond=0)
        start, end = s.isoformat(), now.isoformat()
    elif preset == "week":
        s = now - timedelta(days=7)
        start, end = s.isoformat(), now.isoformat()
    # filter user
    if user:
        df = df[df["User"] == user]
    # filter range
    if start:
        try:
            sd = pd.to_datetime(start)
            df = df[df["Time_dt"] >= sd]
        except Exception:
            pass
    if end:
        try:
            ed = pd.to_datetime(end)
            df = df[df["Time_dt"] <= ed]
        except Exception:
            pass
    if live:
        try:
            n = int(request.args.get("n", 500))
        except:
            n = 500
        df = df.tail(n)

    # convert to list of dicts
    out = []
    for _, r in df.iterrows():
        out.append({"Time": str(r.get("Time","")), "Status": str(r.get("Status","")), "User": str(r.get("User",""))})
    return jsonify(out)

@app.route("/api/score")
def api_score():
    """
    returns per-user focus summary (Total, FocusedCount, Percent)
    optional filters: start,end,preset
    """
    df = read_csv()
    preset = request.args.get("preset","").lower()
    start = request.args.get("start")
    end = request.args.get("end")
    now = datetime.now()
    if preset == "today":
        s = now.replace(hour=0,minute=0,second=0,microsecond=0)
        start, end = s.isoformat(), now.isoformat()
    elif preset == "week":
        s = now - timedelta(days=7)
        start, end = s.isoformat(), now.isoformat()

    if start:
        try:
            sd = pd.to_datetime(start)
            df = df[df["Time_dt"] >= sd]
        except:
            pass
    if end:
        try:
            ed = pd.to_datetime(end)
            df = df[df["Time_dt"] <= ed]
        except:
            pass

    if df.empty:
        return jsonify([])

    grouped = df.groupby("User")["Status"].apply(list).to_dict()
    result = []
    for user, statuses in grouped.items():
        total = len(statuses)
        focused = sum(1 for s in statuses if str(s).strip().lower().startswith("focus"))
        pct = round((focused/total)*100,1) if total>0 else 0.0
        result.append({"user": user, "total": total, "focused": focused, "percent": pct})
    # sort by percent desc
    result = sorted(result, key=lambda x: x["percent"], reverse=True)
    return jsonify(result)

@app.route("/download/csv")
def download_csv():
    df = read_csv()
    start = request.args.get("start")
    end = request.args.get("end")
    preset = request.args.get("preset","").lower()
    now = datetime.now()
    if preset == "today":
        s = now.replace(hour=0,minute=0,second=0,microsecond=0)
        start, end = s.isoformat(), now.isoformat()
    elif preset == "week":
        s = now - timedelta(days=7)
        start, end = s.isoformat(), now.isoformat()
    if start:
        try:
            sd = pd.to_datetime(start)
            df = df[df["Time_dt"] >= sd]
        except: pass
    if end:
        try:
            ed = pd.to_datetime(end)
            df = df[df["Time_dt"] <= ed]
        except: pass
    buf = io.StringIO()
    df.drop(columns=["Time_dt"], errors="ignore").to_csv(buf, index=False)
    buf.seek(0)
    return send_file(io.BytesIO(buf.getvalue().encode('utf-8')), mimetype='text/csv', as_attachment=True, download_name="focus_report.csv")

# SSE generator for live updates + alerts
def generate_sse():
    last_size = os.path.getsize(LOG_FILE) if os.path.exists(LOG_FILE) else 0
    # we will keep track of last status per user to detect transition to Not Focused
    last_status = {}
    while True:
        time.sleep(1)
        try:
            if not os.path.exists(LOG_FILE):
                continue
            size = os.path.getsize(LOG_FILE)
            if size > last_size:
                # send updated tail
                df = read_csv().tail(500)
                payload = df.to_dict(orient="records")
                yield f"event: update\ndata: {json.dumps(payload)}\n\n"

                # check latest per user and see if alert condition met
                # alert condition example: last 3 entries for a user are Not Focused
                grouped = df.groupby("User")
                for user, g in grouped:
                    statuses = list(g["Status"].astype(str).str.lower())
                    if len(statuses) >= 3:
                        last3 = statuses[-3:]
                        if all("not" in s or "no" in s for s in last3):
                            # if previously not alerted for this user (or state changed), send alert
                            prev = last_status.get(user)
                            if prev != "alert":
                                # send alert event
                                alert_payload = {"user": user, "message": f"{user} is not focused (several recent samples)."}
                                yield f"event: alert\ndata: {json.dumps(alert_payload)}\n\n"
                                last_status[user] = "alert"
                        else:
                            last_status[user] = "ok"
                    else:
                        # small data: update last_status
                        last_status[user] = "ok"

                last_size = size
            else:
                # heartbeat
                yield f"event: ping\ndata: {int(time.time())}\n\n"
        except GeneratorExit:
            break
        except Exception:
            # ignore errors and continue
            continue

@app.route("/stream")
def stream():
    return Response(generate_sse(), mimetype="text/event-stream")

if __name__ == "__main__":
    os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
    app.run(host="0.0.0.0", port=5000, debug=True)
