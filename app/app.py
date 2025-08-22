from flask import Flask, render_template, request, jsonify, send_from_directory
from werkzeug.utils import secure_filename
import os
from analysis import run_interview_analysis
from feedback import get_feedback

app = Flask(__name__)

Answer = []


BASE_UPLOAD = "uploads"
VOICE_DIR = os.path.join(BASE_UPLOAD, "voice")
VIDEO_DIR = os.path.join(BASE_UPLOAD, "video")
TEXT_DIR  = os.path.join(BASE_UPLOAD, "text")

# Create directories if not exist
for d in [VOICE_DIR, VIDEO_DIR, TEXT_DIR]:
    os.makedirs(d, exist_ok=True)

#--------------------------------Audio--------------------------------
@app.route("/api/upload/voice", methods=["POST"])
def upload_Audio():
    print('Called upload_Audio')
    if "file" not in request.files:
        return jsonify({"error": "No voice file uploaded"}), 400
    audio = request.files["file"]
    question = request.form["question"]
    filename = secure_filename(audio.filename)
    save_path = os.path.join(VOICE_DIR, filename)
    audio.save(save_path)
    
    json_data = run_interview_analysis(save_path)  
    feedback = get_feedback(json_data, question)
    Answer.append(feedback)
    print(feedback)
    print()
    return jsonify({"message": "Voice uploaded", "path": f"/voice/{filename}"})


#--------------------------------Video--------------------------------
@app.route("/api/upload/video", methods=["POST"])
def upload_video():
    if "file" not in request.files:
        return jsonify({"error": "No video file uploaded"}), 400
    
    f = request.files["file"]
    question = request.form.get("question", "")  # Optional, if you want to use question
    filename = secure_filename(f.filename)
    save_path = os.path.join(VIDEO_DIR, filename)
    f.save(save_path)
    json_data = run_interview_analysis(save_path)
    feedback = get_feedback(json_data, question)
    Answer.append(feedback)
    return jsonify({"message": "Video uploaded", "path": f"/video/{filename}"})

#--------------------------------Text--------------------------------
@app.route("/api/upload/text", methods=["POST"])
def upload_text():
    if "file" not in request.files:
        return jsonify({"error": "No text file uploaded"}), 400
    
    f = request.files["file"]
    question = request.form.get("question", "")  # Optional, if you want to use question
    filename = secure_filename(f.filename)
    save_path = os.path.join(TEXT_DIR, filename)
    f.save(save_path)
    json_data = run_interview_analysis(save_path)
    feedback = get_feedback(jsonify(json_data), question)
    Answer.append(feedback)
    return jsonify({"message": "Text uploaded", "path": f"/text/{filename}"})

#-------------------------------Output----------------------------
@app.route("/api/output", methods=["GET"])
def get_output():
    res = Answer
    Answer = []
    return jsonify(res)

@app.route('/', methods=["GET"])
def home():
    return render_template('index.html')

if __name__ == "__main__":
    app.run(port=8089, debug=True)