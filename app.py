from http.server import BaseHTTPRequestHandler, HTfrom http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs, quote
import urllib.request
import json
import os

PORT = int(os.environ.get("PORT", 5000))
KEY = os.environ.get("GEMINI_API_KEY", "")

class NotreServeur(BaseHTTPRequestHandler):
    def do_GET(self):
        adresse = urlparse(self.path)
        chemin = adresse.path
        parametres = parse_qs(adresse.query)
        if chemin == "/":
            self.repondre(200, "Serveur Alta AI en ligne !".encode("utf-8"), "text/plain; charset=utf-8")
            return
        if chemin == "/api/chat":
            question = parametres.get("q", [""])[0]
            reponse = self.cerveau(question)
            corps = json.dumps({"reply": reponse}).encode("utf-8")
            self.repondre(200, corps, "application/json; charset=utf-8")
            return
        if chemin == "/api/image":
            prompt = parametres.get("prompt", ["a lion"])[0]
            image = self.generer_image(prompt)
            if image:
                self.repondre(200, image, "image/jpeg")
            else:
                self.repondre(502, "Image impossible".encode(), "text/plain")
            return
        self.repondre(404, "Page introuvable".encode(), "text/plain")

    def repondre(self, code, corps, type_contenu):
        self.send_response(code)
        self.send_header("Content-Type", type_contenu)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(corps)

    def cerveau(self, question):
        ordre = "Tu es Alta AI, un assistant tres intelligent cree par ton Chef a Lubumbashi. Reponds en francais simple et clair.\nUtilisateur: " + question
        url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key=" + KEY
        data = json.dumps({"contents": [{"parts": [{"text": ordre}]}]}).encode()
        req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                res = json.loads(r.read())
            return res["candidates"][0]["content"]["parts"][0]["text"].strip()
        except Exception as e:
            return "Erreur cerveau: " + str(e)

    def generer_image(self, prompt):
        prompt_pro = prompt + ", ultra detailed, realistic, beautiful lighting, sharp focus, high quality"
        url = "https://image.pollinations.ai/prompt/" + quote(prompt_pro)
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return r.read()
        except Exception:
            return None

HTTPServer(("0.0.0.0", PORT), NotreServeur).serve_forever()
