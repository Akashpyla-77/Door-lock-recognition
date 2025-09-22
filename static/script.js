const video = document.getElementById('webcam');
const canvas = document.getElementById('overlay');
const ctx = canvas.getContext('2d');
let streaming = false;

async function startWebcam() {
    if (streaming) return;
    try {
        const stream = await navigator.mediaDevices.getUserMedia({ video: true });
        video.srcObject = stream;
        video.addEventListener('loadedmetadata', () => {
            canvas.width = video.videoWidth;
            canvas.height = video.videoHeight;
            streaming = true;
            requestAnimationFrame(processFrame);
        });
    } catch (err) {
        alert('Error accessing webcam: ' + err);
    }
}

async function processFrame() {
    if (!streaming) return;
    const tempCanvas = document.createElement('canvas');
    tempCanvas.width = video.videoWidth;
    tempCanvas.height = video.videoHeight;
    const tempCtx = tempCanvas.getContext('2d');
    tempCtx.drawImage(video, 0, 0, tempCanvas.width, tempCanvas.height);
    const dataURL = tempCanvas.toDataURL('image/jpeg');

    try {
        const response = await fetch('/detect_faces', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ image: dataURL })
        });
        const result = await response.json();
        drawFaces(result.faces);
    } catch (err) {
        console.error(err);
    }
    requestAnimationFrame(processFrame);
}

function drawFaces(faces) {
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    faces.forEach(face => {
        ctx.strokeStyle = '#00FF00';
        ctx.lineWidth = 3;
        ctx.strokeRect(face.x, face.y, face.width, face.height);
        ctx.fillStyle = '#00FF00';
        ctx.font = '20px Arial';
        ctx.fillText(face.name, face.x, face.y - 10);
    });
}
