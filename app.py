from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs, quote
import urllib.request
import json
import os

PORT = int(os.environ.get("PORT", 5000))

class NotreServeur(BaseHTTPRequestHandler):

    def do_GET(self):
        adresse = urlparse(self.path)
        chemin = adresse.path
        parametres = parse_qs(adresse.query)

        if chemin == "/":
            self.repondre(200, "Serveur Alta AI en ligne !".encode("utf-8"),
                          "text/plain; charset=utf-8")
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
        ordre = ("Tu es Alta AI, un assistant tres intelligent cree par "
                 "ton Chef a Lubumbashi. Reponds en francais simple et "
                 "clair.\nUtilisateur: " + question + "\nAlta AI:")
        url = "https://text.pollinations.ai/" + quote(ordre)
        try:
            with urllib.request.urlopen(url, timeout=30) as r:
                return r.read().decode("utf-8").strip()
        except Exception:
            return "Mon serveur n'a pas pu joindre le cerveau en ligne."

    def generer_image(self, prompt):
        prompt_pro = (prompt + ", ultra detailed, realistic, "
                      "beautiful lighting, sharp focus, high quality")
        url = ("https://image.pollinations.ai/prompt/" + quote(prompt_pro) +
               "?width=1024&height=1024&model=flux&enhance=true")
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return r.read()
        except Exception:
            return None

    def log_message(self, format, *args):
        print("Requete:", self.path)

print("Serveur Alta AI lance sur le port", PORT)
HTTPServer(("0.0.0.0", PORT), NotreServeur).serve_forever()
