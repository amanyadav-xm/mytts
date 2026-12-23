import asyncio
import os
import re
import tempfile
from io import BytesIO

import edge_tts
from flask import Flask, jsonify, render_template_string, request, send_file

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 64 * 1024  # Request body limit: 64 KB

MAX_CHARS = 5000

# Keep this list explicit so users only see voices known to Edge TTS.
VOICES = {
    "en-US-AriaNeural": {"label": "Aria · US English · Female", "language": "English (US)"},
    "en-US-GuyNeural": {"label": "Guy · US English · Male", "language": "English (US)"},
    "en-GB-SoniaNeural": {"label": "Sonia · UK English · Female", "language": "English (UK)"},
    "en-GB-RyanNeural": {"label": "Ryan · UK English · Male", "language": "English (UK)"},
    "hi-IN-SwaraNeural": {"label": "Swara · Hindi · Female", "language": "Hindi"},
    "hi-IN-MadhurNeural": {"label": "Madhur · Hindi · Male", "language": "Hindi"},
    "en-IN-NeerjaNeural": {"label": "Neerja · Indian English · Female", "language": "English (India)"},
    "en-IN-PrabhatNeural": {"label": "Prabhat · Indian English · Male", "language": "English (India)"},
}

HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta name="theme-color" content="#090711">
  <meta name="description" content="Aman TTS is a free text-to-speech tool. Turn text into downloadable speech audio.">
  <title>Aman TTS — Give your words a voice</title>
  <style>
    :root{color-scheme:dark;--bg:#090711;--panel:#12101e;--panel2:#191528;--line:#2b2540;--muted:#a7a0ba;--text:#f7f4ff;--purple:#8b5cf6;--purple2:#6d28d9;--pink:#c084fc}
    *{box-sizing:border-box}body{margin:0;min-height:100vh;background:radial-gradient(ellipse at 12% 0%,#241341 0,transparent 34%),radial-gradient(ellipse at 95% 18%,#17113b 0,transparent 30%),var(--bg);font-family:Inter,ui-sans-serif,system-ui,-apple-system,Segoe UI,Roboto,Arial;color:var(--text)}
    .wrap{width:min(980px,calc(100% - 32px));margin:0 auto;padding:28px 0 34px}.nav{display:flex;align-items:center;justify-content:space-between;margin-bottom:54px}.brand{display:flex;align-items:center;gap:11px;font-weight:800;letter-spacing:.08em}.logo{width:39px;height:39px;border-radius:13px;display:grid;place-items:center;background:linear-gradient(135deg,#a78bfa,#6d28d9);box-shadow:0 8px 28px #7c3aed55}.logo svg{width:22px}.pill{font-size:12px;color:#c4b5fd;border:1px solid #6546a0;background:#25183b;padding:7px 11px;border-radius:99px}
    .hero{text-align:center;margin:0 auto 30px;max-width:700px}.eyebrow{color:#c4b5fd;font-size:12px;font-weight:700;letter-spacing:.17em;text-transform:uppercase}.hero h1{font-size:clamp(36px,6vw,58px);line-height:1.06;letter-spacing:-.045em;margin:13px 0}.hero h1 span{background:linear-gradient(90deg,#c4b5fd,#a78bfa,#e9d5ff);-webkit-background-clip:text;background-clip:text;color:transparent}.hero p{color:var(--muted);font-size:16px;line-height:1.65;margin:0}
    .workspace{display:grid;grid-template-columns:1.25fr .75fr;gap:18px}.card{background:linear-gradient(160deg,#171326ed,#100e19f2);border:1px solid var(--line);border-radius:22px;padding:22px;box-shadow:0 18px 55px #0005}.card h2{font-size:16px;margin:0 0 16px;letter-spacing:-.01em}.labelrow{display:flex;justify-content:space-between;align-items:center;margin-bottom:10px}.label{font-size:13px;font-weight:650}.count{font-size:12px;color:var(--muted)}textarea{width:100%;min-height:270px;resize:vertical;background:#0d0b15;border:1px solid #332b49;border-radius:14px;padding:16px;color:var(--text);font:15px/1.65 inherit;outline:none;transition:.2s}textarea:focus,select:focus,input:focus{border-color:#9b76f6;box-shadow:0 0 0 3px #8b5cf622}textarea::placeholder{color:#706981}.text-actions{display:flex;justify-content:space-between;gap:10px;margin-top:10px;color:var(--muted);font-size:12px}.linkbtn{background:none;border:0;color:#c4b5fd;cursor:pointer;font:inherit;padding:0}.field{margin-bottom:17px}.field label{display:block;font-size:12px;color:#c8c1d7;font-weight:650;margin-bottom:8px}select{width:100%;padding:12px 13px;border-radius:11px;border:1px solid #342c49;background:#0d0b15;color:#f7f4ff;font-size:14px;outline:none}.rangehead{display:flex;justify-content:space-between;font-size:12px;color:#c8c1d7;margin-bottom:10px}input[type=range]{width:100%;accent-color:#a78bfa}.rangeends{display:flex;justify-content:space-between;color:#827a96;font-size:11px;margin-top:5px}
    .primary{width:100%;border:0;border-radius:12px;padding:14px 16px;margin-top:7px;background:linear-gradient(100deg,#7c3aed,#9b5cf6);color:white;font-weight:750;font-size:14px;cursor:pointer;box-shadow:0 8px 25px #7c3aed44;transition:transform .15s,filter .15s}.primary:hover{filter:brightness(1.12);transform:translateY(-1px)}.primary:disabled{opacity:.55;cursor:wait;transform:none}.hint{font-size:11px;line-height:1.5;color:#89819d;margin:12px 2px 0}
    .result{margin-top:18px;display:none}.result.show{display:block}.playerbox{background:#0d0b15;border:1px solid #332b49;border-radius:15px;padding:15px}.resulttop{display:flex;justify-content:space-between;align-items:center;margin-bottom:13px}.resulttop strong{font-size:13px}.ready{font-size:11px;color:#86efac}.audio{width:100%;height:38px}.download{display:flex;align-items:center;justify-content:center;gap:8px;margin-top:12px;text-decoration:none;color:#e9ddff;background:#24183b;border:1px solid #5b3c91;border-radius:10px;padding:11px;font-size:13px;font-weight:700}.status{display:none;margin-top:14px;padding:11px 13px;border-radius:11px;font-size:13px;line-height:1.45}.status.show{display:block}.status.error{background:#3b1520;color:#fecdd3;border:1px solid #7f1d35}.status.info{background:#20183a;color:#ddd6fe;border:1px solid #4c367c}
    .features{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin-top:18px}.feature{border:1px solid #28223a;background:#100e19aa;border-radius:15px;padding:15px}.feature b{display:block;font-size:13px;margin:8px 0 4px}.feature span{font-size:11px;color:var(--muted);line-height:1.45}.ficon{color:#c4b5fd;font-size:18px}.footer{text-align:center;color:#746d85;font-size:11px;margin-top:30px;line-height:1.7}.footer a{color:#b9a2ed;text-decoration:none}
    @media(max-width:720px){.nav{margin-bottom:38px}.workspace{grid-template-columns:1fr}.card{padding:18px}.features{grid-template-columns:1fr}.hero p{font-size:14px}textarea{min-height:210px}}
  </style>
</head>
<body>
<div class="wrap">
  <nav class="nav">
    <div class="brand"><div class="logo"><svg viewBox="0 0 24 24" fill="none" stroke="white" stroke-width="2" stroke-linecap="round"><path d="M3 10v4M7 6v12M11 3v18M15 7v10M19 10v4M22 11v2"/></svg></div> AMAN TTS</div>
    <div class="pill">✦ Free text to speech</div>
  </nav>
  <header class="hero">
    <div class="eyebrow">TEXT · VOICE · AUDIO</div>
    <h1>Give your words <span>a voice.</span></h1>
    <p>Turn your text into clear, natural-sounding speech. Choose a voice, adjust the pace, and download your audio.</p>
  </header>
  <main class="workspace">
    <section class="card">
      <div class="labelrow"><span class="label">Your text</span><span class="count" id="counter">0 / 5,000</span></div>
      <textarea id="text" maxlength="5000" placeholder="Type or paste the text you want to hear...&#10;&#10;Try a paragraph, an announcement, or your study notes."></textarea>
      <div class="text-actions"><span>Up to 5,000 characters</span><button class="linkbtn" id="clearBtn" type="button">Clear text</button></div>
      <div id="status" class="status" role="status" aria-live="polite"></div>
      <div class="result" id="result">
        <div class="playerbox">
          <div class="resulttop"><strong>Your generated audio</strong><span class="ready">● Ready</span></div>
          <audio id="audio" class="audio" controls></audio>
          <a id="download" class="download" download="aman-tts-audio.mp3" href="#">↓ Download MP3</a>
        </div>
      </div>
    </section>
    <aside class="card">
      <h2>Voice settings</h2>
      <div class="field"><label for="voice">VOICE & LANGUAGE</label><select id="voice">
        <option value="en-US-AriaNeural">Aria · US English · Female</option>
        <option value="en-US-GuyNeural">Guy · US English · Male</option>
        <option value="en-GB-SoniaNeural">Sonia · UK English · Female</option>
        <option value="en-GB-RyanNeural">Ryan · UK English · Male</option>
        <option value="en-IN-NeerjaNeural">Neerja · Indian English · Female</option>
        <option value="en-IN-PrabhatNeural">Prabhat · Indian English · Male</option>
        <option value="hi-IN-SwaraNeural">Swara · Hindi · Female</option>
        <option value="hi-IN-MadhurNeural">Madhur · Hindi · Male</option>
      </select></div>
      <div class="field"><div class="rangehead"><label for="speed" style="margin:0">SPEECH SPEED</label><strong id="speedValue">1.0×</strong></div>
        <input id="speed" type="range" min="0.5" max="2" step="0.1" value="1">
        <div class="rangeends"><span>0.5× Slower</span><span>2× Faster</span></div>
      </div>
      <button class="primary" id="generateBtn" type="button">♫ &nbsp; Generate speech</button>
      <p class="hint">Audio is generated when you click the button. Keep this page open until generation finishes.</p>
    </aside>
  </main>
  <section class="features">
    <div class="feature"><div class="ficon">◉</div><b>Natural voices</b><span>Choose from supported English and Hindi voices.</span></div>
    <div class="feature"><div class="ficon">♫</div><b>Listen instantly</b><span>Preview generated speech in the browser.</span></div>
    <div class="feature"><div class="ficon">↓</div><b>Download audio</b><span>Save your generated speech as an MP3 file.</span></div>
  </section>
  <footer class="footer">Aman TTS · A simple tool for turning text into speech.<br>Speech is generated using Microsoft Edge's online text-to-speech service through the Edge TTS Python package. Internet access is required.</footer>
</div>
<script>
const textBox=document.getElementById('text'),counter=document.getElementById('counter'),speed=document.getElementById('speed'),speedValue=document.getElementById('speedValue');
const statusBox=document.getElementById('status'),result=document.getElementById('result'),audio=document.getElementById('audio'),download=document.getElementById('download'),generateBtn=document.getElementById('generateBtn');
let currentUrl=null;
function showStatus(message,type='info'){statusBox.textContent=message;statusBox.className='status show '+type;}
function clearStatus(){statusBox.className='status';statusBox.textContent='';}
textBox.addEventListener('input',()=>counter.textContent=`${textBox.value.length.toLocaleString()} / 5,000`);
speed.addEventListener('input',()=>speedValue.textContent=Number(speed.value).toFixed(1)+'×');
document.getElementById('clearBtn').addEventListener('click',()=>{textBox.value='';counter.textContent='0 / 5,000';clearStatus();result.classList.remove('show');audio.pause();audio.removeAttribute('src');if(currentUrl)URL.revokeObjectURL(currentUrl);currentUrl=null;});
generateBtn.addEventListener('click',async()=>{
  const text=textBox.value.trim();
  if(!text){showStatus('Please enter some text before generating speech.','error');textBox.focus();return;}
  if(text.length>5000){showStatus('Please keep your text within 5,000 characters.','error');return;}
  generateBtn.disabled=true;generateBtn.textContent='Generating audio…';showStatus('Creating your audio. This can take a little while for longer text.');result.classList.remove('show');
  try{
    const response=await fetch('/api/tts',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({text,voice:document.getElementById('voice').value,speed:Number(speed.value)})});
    if(!response.ok){let message='Speech generation failed. Please try again.';try{const data=await response.json();message=data.error||message;}catch(e){}throw new Error(message);}
    const blob=await response.blob();
    if(currentUrl)URL.revokeObjectURL(currentUrl);
    currentUrl=URL.createObjectURL(blob);audio.src=currentUrl;download.href=currentUrl;result.classList.add('show');clearStatus();audio.play().catch(()=>{});
  }catch(error){showStatus(error.message||'Something went wrong. Please try again.','error');}
  finally{generateBtn.disabled=false;generateBtn.textContent='♫  Generate speech';}
});
window.addEventListener('beforeunload',()=>{if(currentUrl)URL.revokeObjectURL(currentUrl);});
</script>
</body>
</html>"""


@app.get("/")
def home():
    return render_template_string(HTML)


@app.get("/health")
def health():
    return jsonify({"status": "ok"})


@app.post("/api/tts")
def text_to_speech():
    data = request.get_json(silent=True) or {}
    text = data.get("text", "")
    voice = data.get("voice", "en-US-AriaNeural")
    speed = data.get("speed", 1.0)

    if not isinstance(text, str) or not text.strip():
        return jsonify({"error": "Please enter some text."}), 400
    text = text.strip()
    if len(text) > MAX_CHARS:
        return jsonify({"error": f"Text must be {MAX_CHARS} characters or fewer."}), 400
    if voice not in VOICES:
        return jsonify({"error": "Please choose a supported voice."}), 400

    try:
        speed = float(speed)
    except (TypeError, ValueError):
        return jsonify({"error": "Invalid speech speed."}), 400
    if not 0.5 <= speed <= 2.0:
        return jsonify({"error": "Speech speed must be between 0.5x and 2.0x."}), 400

    # Edge TTS expects a percentage rate such as +20% or -20%.
    rate_percent = round((speed - 1.0) * 100)
    rate = f"{rate_percent:+d}%"

    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as temp_file:
            temp_path = temp_file.name

        async def create_audio():
            communicate = edge_tts.Communicate(text, voice, rate=rate)
            await communicate.save(temp_path)

        asyncio.run(create_audio())

        with open(temp_path, "rb") as audio_file:
            audio_bytes = audio_file.read()

        if not audio_bytes:
            raise RuntimeError("The speech service returned an empty audio file.")

        return send_file(
            BytesIO(audio_bytes),
            mimetype="audio/mpeg",
            as_attachment=False,
            download_name="aman-tts-audio.mp3",
            max_age=0,
        )
    except Exception:
        app.logger.exception("Text-to-speech generation failed")
        return jsonify({
            "error": "Could not generate speech. Check your internet connection and try again. The voice service may also be temporarily unavailable."
        }), 502
    finally:
        if temp_path and os.path.exists(temp_path):
            try:
                os.remove(temp_path)
            except OSError:
                app.logger.warning("Could not remove temporary audio file: %s", temp_path)


@app.errorhandler(413)
def request_too_large(_error):
    return jsonify({"error": "Request is too large. Please use 5,000 characters or fewer."}), 413


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="0.0.0.0", port=port, debug=False)
