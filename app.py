import os
import base64
from flask import Flask, render_template, request, redirect, jsonify
import numpy as np
import cv2
import face_recognition
from PIL import Image

app = Flask(__name__)
KNOWN_FACES_DIR = "known_faces"
os.makedirs(KNOWN_FACES_DIR, exist_ok=True)

# ----------------------------
# Load known faces
# ----------------------------
def load_known_faces():
    encodings = []
    names = []
    for filename in os.listdir(KNOWN_FACES_DIR):
        if not filename.lower().endswith(('.jpg', '.jpeg', '.png')):
            continue
        path = os.path.join(KNOWN_FACES_DIR, filename)
        image = face_recognition.load_image_file(path)
        face_enc = face_recognition.face_encodings(image)
        if len(face_enc) == 0:
            print(f"[Warning] No face found in {filename}")
            continue
        encodings.append(face_enc[0])
        names.append(os.path.splitext(filename)[0])
    print(f"[Info] Loaded {len(encodings)} known faces: {names}")
    return encodings, names

# ----------------------------
# Routes
# ----------------------------
@app.route("/")
def index():
    return render_template("index.html")

@app.route("/add_faces")
def add_faces():
    return render_template("add_faces.html")

# ----------------------------
# Upload new face
# ----------------------------
@app.route("/upload_face", methods=["POST"])
def upload_face():
    file = request.files.get("face_image")
    name = request.form.get("name").strip()
    if not file or not name:
        return "Upload Failed", 400

    # Convert image to RGB
    img = Image.open(file)
    img = img.convert("RGB")
    img_np = np.array(img)

    # Detect faces
    face_locations = face_recognition.face_locations(img_np)
    if len(face_locations) == 0:
        return "No face detected in uploaded image.", 400

    # Crop first face and resize
    top, right, bottom, left = face_locations[0]
    face_image = img_np[top:bottom, left:right]
    face_image = cv2.resize(face_image, (300, 300))
    save_path = os.path.join(KNOWN_FACES_DIR, f"{name}.jpg")
    face_bgr = cv2.cvtColor(face_image, cv2.COLOR_RGB2BGR)
    cv2.imwrite(save_path, face_bgr)
    print(f"[Info] Saved new face: {save_path}")

    return redirect("/add_faces")

# ----------------------------
# Detect faces in webcam frame
# ----------------------------
@app.route("/detect_faces", methods=["POST"])
def detect_faces():
    data = request.get_json()
    if not data or "image" not in data:
        return jsonify({"faces": []})

    # Decode base64 image
    image_data = data["image"].split(",")[1]
    nparr = np.frombuffer(base64.b64decode(image_data), np.uint8)
    frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

    # Resize for speed
    small_frame = cv2.resize(frame, (0,0), fx=0.5, fy=0.5)
    rgb_small_frame = cv2.cvtColor(small_frame, cv2.COLOR_BGR2RGB)

    # Detect faces
    face_locations = face_recognition.face_locations(rgb_small_frame)
    face_encodings = face_recognition.face_encodings(rgb_small_frame, face_locations)

    # Load known faces
    known_encodings, known_names = load_known_faces()
    faces_data = []

    for (top, right, bottom, left), enc in zip(face_locations, face_encodings):
        top *= 2
        right *= 2
        bottom *= 2
        left *= 2

        name = "Unknown"
        if known_encodings:
            matches = face_recognition.compare_faces(known_encodings, enc, tolerance=0.7)
            if True in matches:
                first_match_index = matches.index(True)
                name = known_names[first_match_index]

        faces_data.append({
            "x": left,
            "y": top,
            "width": right-left,
            "height": bottom-top,
            "name": name
        })

    return jsonify({"faces": faces_data})

if __name__ == "__main__":
    app.run(debug=True)
