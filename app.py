from flask import Flask, request, jsonify
import sqlite3, time, secrets, os

app = Flask(__name__)

# ================= DATABASE =================
conn = sqlite3.connect("backend.db", check_same_thread=False)
cur = conn.cursor()

cur.execute("""
CREATE TABLE IF NOT EXISTS users (
    user_id TEXT PRIMARY KEY,
    plan TEXT,
    key TEXT,
    expire INTEGER,
    ip TEXT
)
""")
conn.commit()

# ================= DURATION =================
def get_duration(plan):
    return {"1":86400,"7":86400*7,"30":86400*30}.get(plan,86400)

# ================= CREATE KEY =================
@app.route("/create_key", methods=["POST"])
def create_key():
    data = request.json
    user_id = str(data.get("user_id"))
    plan = str(data.get("plan","1"))

    key = secrets.token_hex(8)
    expire = int(time.time()) + get_duration(plan)

    cur.execute("""
    INSERT OR REPLACE INTO users VALUES (?, ?, ?, ?, NULL)
    """,(user_id,plan,key,expire))
    conn.commit()

    return jsonify({"status":"🔑 created","key":key})

# ================= VERIFY KEY =================
@app.route("/verify_key", methods=["POST"])
def verify_key():
    data = request.json
    key = data.get("key")
    ip = data.get("ip")

    cur.execute("SELECT expire, ip FROM users WHERE key=?",(key,))
    row = cur.fetchone()

    if not row:
        return jsonify({"status":"❌ invalid"})

    expire, saved_ip = row

    if time.time() > expire:
        return jsonify({"status":"⏳ expired"})

    if saved_ip is None:
        cur.execute("UPDATE users SET ip=? WHERE key=?",(ip,key))
        conn.commit()
        return jsonify({"status":"🔓 activated"})

    if saved_ip != ip:
        return jsonify({"status":"🚫 locked"})

    return jsonify({"status":"✅ valid"})

# ================= RENEW =================
@app.route("/renew_key", methods=["POST"])
def renew_key():
    data = request.json
    user_id = str(data.get("user_id"))
    plan = str(data.get("plan","1"))

    new_key = secrets.token_hex(8)
    expire = int(time.time()) + get_duration(plan)

    cur.execute("""
    UPDATE users SET key=?, expire=?, ip=NULL WHERE user_id=?
    """,(new_key,expire,user_id))
    conn.commit()

    return jsonify({"status":"🔁 renewed","key":new_key})

# ================= HOME =================
@app.route("/")
def home():
    return "🚀 BACKEND FINAL ONLINE ✅"

# ================= RUN =================
if __name__ == "__main__":
    port = int(os.environ.get("PORT",5000))
    app.run(host="0.0.0.0", port=port)