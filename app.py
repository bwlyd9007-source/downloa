from flask import Flask, request, send_file, render_template_string, jsonify
import yt_dlp
import uuid
import os
import threading

app = Flask(__name__)

DOWNLOAD_FOLDER = "downloads"
os.makedirs(DOWNLOAD_FOLDER, exist_ok=True)

jobs = {}

BASE_HTML = """
<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="UTF-8">
<title>Cloud Downloader</title>
</head>

<body style="background:#111;color:white;text-align:center;font-family:Arial">

<h2>🔥 Cloud YouTube Downloader</h2>

<input id="url" placeholder="رابط الفيديو" style="width:80%;padding:10px"><br><br>

<select id="format">
<option value="mp4">MP4 (سريع بدون دمج)</option>
<option value="mp3">MP3 (سحابي)</option>
</select>

<br><br>

<button onclick="start()">تحميل</button>

<p id="status">جاهز</p>

<script>

let jobId;

async function start(){

const url = document.getElementById("url").value;
const format = document.getElementById("format").value;

const res = await fetch("/start", {
method:"POST",
body: new URLSearchParams({url, format})
});

const data = await res.json();
jobId = data.id;

track();
}

async function track(){

const res = await fetch("/status/" + jobId);
const data = await res.json();

document.getElementById("status").innerText =
data.status;

if(data.status === "done"){
const file = await fetch("/file/" + jobId);
const blob = await file.blob();

const a = document.createElement("a");
a.href = URL.createObjectURL(blob);
a.download = data.name;
a.click();

return;
}

setTimeout(track, 1000);
}

</script>

</body>
</html>
"""

@app.route("/")
def home():
    return render_template_string(BASE_HTML)

@app.route("/start", methods=["POST"])
def start():

    url = request.form.get("url")
    fmt = request.form.get("format")

    job_id = str(uuid.uuid4())

    jobs[job_id] = {"status": "starting"}

    def run():

        try:
            out = os.path.join(DOWNLOAD_FOLDER, f"{job_id}.%(ext)s")

            # 🚀 بدون FFmpeg نهائيًا
            if fmt == "mp4":

                ydl_opts = {
                    "format": "best[ext=mp4]",  # ملف جاهز بدون دمج
                    "outtmpl": out,
                    "noplaylist": True
                }

                ext = "mp4"

            else:

                ydl_opts = {
                    "format": "bestaudio[ext=m4a]",  # صوت جاهز
                    "outtmpl": out,
                    "noplaylist": True
                }

                ext = "m4a"

            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                title = info.get("title", "video")

            final = None
            for f in os.listdir(DOWNLOAD_FOLDER):
                if f.startswith(job_id):
                    final = os.path.join(DOWNLOAD_FOLDER, f)

            jobs[job_id] = {
                "status": "done",
                "file": final,
                "name": title + "." + ext
            }

        except Exception as e:
            jobs[job_id] = {"status": str(e)}

    threading.Thread(target=run).start()

    return jsonify({"id": job_id})

@app.route("/status/<job_id>")
def status(job_id):
    return jsonify(jobs.get(job_id, {}))

@app.route("/file/<job_id>")
def file(job_id):
    job = jobs[job_id]
    return send_file(job["file"], as_attachment=True, download_name=job["name"])

if __name__ == "__main__":
    app.run(debug=True)