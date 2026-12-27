from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs, quote
import urllib.request
import json
import os
import threading

PORT = int(os.environ.get("PORT", 5000))
CLE = os.environ.get("GEMINI_API_KEY", "")
WHATSAPP_TOKEN = os.environ.get("WHATSAPP_TOKEN", "")
VERIFY_TOKEN = os.environ.get("VERIFY_TOKEN", "alta_verify_2026")

class NotreServeur(BaseHTTPRequestHandler):

    def do_GET(self):
        adresse = urlparse(self.path)
        chemin = adresse.path
        parametres = parse_qs(adresse.query)

        # Verification du webhook WhatsApp par Meta
        if chemin == "/webhook":
            mode = parametres.get("hub.mode", [""])[0]
            token = parametres.get("hub.verify_token", [""])[0]
            challenge = parametres.get("hub.challenge", [""])[0]
            if mode == "subscribe" and token == VERIFY_TOKEN:
                self.repondre(200, challenge.encode(), "text/plain")
            else:
                self.repondre(403, b"Token refuse", "text/plain")
            return

        if chemin == "/":
            self.repondre(200, "Serveur Alta AI en ligne !".encode("utf-8"),
                          "text/plain; charset=utf-8")
            return

        if chemin == "/api/chat":
            question = parametres.get("q", [""])[0]
            reponse = self.cerveau(question)
            corps = json.dumps({"reponse": reponse}).encode("utf-8")
            self.repondre(200, corps, "application/json; charset=utf-8")
            return

        if chemin == "/api/image":
            invite = parametres.get("invite", ["un lion"])[0]
            image = self.image_generer(invite)
            if image:
                self.repondre(200, image, "image/jpeg")
            else:
                self.repondre(502, "Image impossible".encode(), "text/plain")
            return

        self.repondre(404, "Page introuvable".encode(), "text/plain")

    def do_POST(self):
        adresse = urlparse(self.path)
        if adresse.path != "/webhook":
            self.repondre(404, b"Page introuvable", "text/plain")
            return
        longueur = int(self.headers.get("Content-Length", 0))
        corps = self.rfile.read(longueur)
        self.repondre(200, b"OK", "text/plain")
        threading.Thread(target=self.traiter_whatsapp,
                         args=(corps,), daemon=True).start()

    def traiter_whatsapp(self, corps):
        try:
            donnees = json.loads(corps.decode("utf-8"))
            valeur = donnees["entry"][0]["changes"][0]["value"]
            messages = valeur.get("messages", [])
            if not messages:
                return
            message = messages[0]
            if message.get("type") != "text":
                return
            numero_client = message["from"]
            texte = message["text"]["body"]
            id_numero = valeur["metadata"]["phone_number_id"]
            reponse = self.cerveau(texte)
            self.envoyer_whatsapp(id_numero, numero_client, reponse)
        except Exception as e:
            print("Erreur WhatsApp :", e)

    def envoyer_whatsapp(self, id_numero, destinataire, texte):
        url = "https://graph.facebook.com/v21.0/" + id_numero + "/messages"
        donnees = json.dumps({
            "messaging_product": "whatsapp",
            "to": destinataire,
            "type": "text",
            "text": {"body": texte}
        }).encode("utf-8")
        req = urllib.request.Request(url, data=donnees, headers={
            "Content-Type": "application/json",
            "Authorization": "Bearer " + WHATSAPP_TOKEN
        })
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                print("WhatsApp envoye :", r.status)
        except Exception as e:
            print("Envoi WhatsApp impossible :", e)

    def repondre(self, code, corps, type_contenu):
        self.send_response(code)
        self.send_header("Content-Type", type_contenu)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(corps)

    def cerveau(self, question):
        ordre = ("Tu es Alta AI, un assistant tres intelligent cree par "
                 "ton Chef a Lubumbashi. Reponds en francais simple et "
                 "clair. Genere exactement ce qu'on te demande.\n"
                 "Utilisateur: " + question + "\nAlta AI:")
        url = ("https://generativelanguage.googleapis.com/v1beta/models/"
               "gemini-2.5-flash:generateContent?key=" + CLE)
        donnees = json.dumps(
            {"contents": [{"parts": [{"text": ordre}]}]}).encode()
        req = urllib.request.Request(
            url, data=donnees,
            headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                res = json.loads(r.read().decode())
            return res["candidates"][0]["content"]["parts"][0]["text"].strip()
        except Exception as e:
            return "Erreur cerveau : " + str(e)

    def image_generer(self, invite):
        prompt_pro = (invite + ", ultra detailed, realistic, "
                      "eclairage magnifique, mise au point nette, haute qualite")
        url = ("https://image.pollinations.ai/prompt/" + quote(prompt_pro) +
               "?width=1024&height=1024&model=flux&enhance=true")
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return r.read()
        except Exception:
            return None

    def log_message(self, format, *args):
        print(self.path)

HTTPServer(("0.0.0.0", PORT), NotreServeur).serve_forever()
