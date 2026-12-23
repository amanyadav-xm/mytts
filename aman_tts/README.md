# Aman TTS

A dark premium Flask text-to-speech web app powered by Edge TTS.

## Run locally

1. Install Python 3.10+.
2. Open a terminal in this folder.
3. Create and activate a virtual environment:

   Windows Git Bash:
   ```bash
   python -m venv venv
   source venv/Scripts/activate
   ```

   macOS/Linux:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```

4. Install packages:
   ```bash
   pip install -r requirements.txt
   ```
5. Start:
   ```bash
   python main.py
   ```
6. Visit http://127.0.0.1:5000

Internet access is required for Edge TTS speech generation.

## Deploy to Render

1. Push `main.py`, `requirements.txt`, and `render.yaml` to a GitHub repository.
2. In Render, choose **New + → Blueprint** and connect that repository.
3. Render reads `render.yaml` and creates the web service.
4. Wait for deployment, then open the generated `onrender.com` URL.
5. Test `/health`; it should return `{"status":"ok"}`.

You can also create a Render Web Service manually:
- Build command: `pip install -r requirements.txt`
- Start command: `gunicorn main:app --workers 2 --threads 4 --timeout 120`

## Notes

- No API key is required by this app.
- Edge TTS uses Microsoft's online speech service; it requires internet and is subject to that service's availability and terms.
- The app limits input to 5,000 characters and exposes a small fixed set of voices.
- Do not use it for sensitive/private text. The text is sent to the online speech service for processing.
- Render's free instances may sleep when idle and can have limited CPU/memory. Longer text may take time or hit platform limits.
