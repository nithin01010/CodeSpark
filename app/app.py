from flask import Flask, render_template, request, jsonify
from werkzeug.utils import secure_filename
import os
from analysis import run_interview_analysis
from feedback import get_feedback

app = Flask(__name__)

Answer = []
TOTAL_QUESTIONS = 5  # Set this to the total number of interview questions expected

BASE_UPLOAD = "uploads"
VOICE_DIR = os.path.join(BASE_UPLOAD, "voice")
VIDEO_DIR = os.path.join(BASE_UPLOAD, "video")
TEXT_DIR = os.path.join(BASE_UPLOAD, "text")

# Create directories if they don't exist
for d in [VOICE_DIR, VIDEO_DIR, TEXT_DIR]:
    os.makedirs(d, exist_ok=True)

# ------------------------------- Audio -------------------------------
@app.route("/api/upload/voice", methods=["POST"])
def upload_audio():
    global Answer
    if "file" not in request.files:
        return jsonify({"error": "No voice file uploaded"}), 400

    audio = request.files["file"]
    question = request.form.get("question", "")
    filename = secure_filename(audio.filename)
    save_path = os.path.join(VOICE_DIR, filename)
    audio.save(save_path)

    json_data = run_interview_analysis(save_path)
    feedback = get_feedback(json_data, question)
    Answer.append(feedback)
    print(f"Received answer {len(Answer)}/{TOTAL_QUESTIONS}: {feedback}")

    return jsonify({"message": "Voice uploaded", "path": f"/voice/{filename}"})


# ------------------------------- Output -------------------------------
@app.route("/api/output", methods=["GET"])
def get_output():
    global Answer
    if len(Answer) < TOTAL_QUESTIONS:
        # Not all answers received yet
        return jsonify({"status": "pending", "received": len(Answer)})
    
    # All answers received, return feedback and reset
    res = Answer.copy()
    Answer = []
    return jsonify(res)

@app.route('/output', methods=["GET"])
def output_page():
    """
    Render the output page immediately. The frontend will poll /api/output
    until all answers are ready, showing the loading overlay in the meantime.
    """
    return render_template('output.html')



@app.route('/', methods=["GET"])
def home():
    return render_template('index.html')

if __name__ == "__main__":
    app.run(port=8089, debug=True)