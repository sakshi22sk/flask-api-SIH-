import os
import csv
import json
from datetime import datetime
from flask import Flask, request, jsonify
from flask_cors import CORS
from openai import OpenAI
from dotenv import load_dotenv

# ------------------ Load Env ------------------
load_dotenv()
API_KEY = os.getenv("GEMINI_API_KEY")
if not API_KEY:
    raise ValueError("GEMINI_API_KEY not found in .env file")

# ------------------ Flask Setup ------------------
app = Flask(__name__)
CORS(app)

client = OpenAI(api_key=API_KEY)
CSV_FILE = "data.csv"

# ------------------ Ensure CSV Exists ------------------
if not os.path.exists(CSV_FILE):
    with open(CSV_FILE, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(["id","timestamp","type","message","priority","lat","lng","supplies"])

# ------------------ Gemini System Role ------------------
SYSTEM_ROLE = {
    "role": "system",
    "content": """
You are an Emergency Classification Bot.
Classify any emergency message into:
1. Type: Fire, Medical, Accident, Crime, Other
2. Priority Level: High, Medium, Low
3. Suggested Supplies needed based on the message

Respond **only in JSON** with keys: 'type', 'priority', 'supplies'
"""
}

# ------------------ API Routes ------------------

@app.route('/report_emergency', methods=['POST'])
def report_emergency():
    data = request.json
    message = data.get("message")
    lat = data.get("lat")
    lng = data.get("lng")

    if not message:
        return jsonify({"error": "Message is required"}), 400

    # Call Gemini/OpenAI API
    try:
        response = client.chat.completions.create(
            model="gemini-1",
            messages=[SYSTEM_ROLE, {"role":"user","content": message}]
        )
        content = response.choices[0].message.content
        gemini_output = json.loads(content)
    except Exception as e:
        gemini_output = {}
        print("Error parsing Gemini response:", e)

    emergency_type = gemini_output.get("type","Other")
    priority = gemini_output.get("priority","Medium")
    supplies = gemini_output.get("supplies",[])

    # Save to CSV
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    emergency_id = str(int(datetime.now().timestamp()*1000))
    with open(CSV_FILE, 'a', newline='') as f:
        writer = csv.writer(f)
        writer.writerow([emergency_id, timestamp, emergency_type, message, priority, lat, lng, json.dumps(supplies)])

    return jsonify({
        "id": emergency_id,
        "timestamp": timestamp,
        "type": emergency_type,
        "priority": priority,
        "message": message,
        "lat": lat,
        "lng": lng,
        "supplies": supplies
    })

@app.route('/emergencies', methods=['GET'])
def get_emergencies():
    emergencies = []
    with open(CSV_FILE, 'r') as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                row["supplies"] = json.loads(row["supplies"])
            except:
                row["supplies"] = []
            emergencies.append(row)
    return jsonify(emergencies)

# ------------------ Main ------------------
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)


