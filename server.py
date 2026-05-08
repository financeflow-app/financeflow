from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import urllib.request
import urllib.error
import json
import base64
import os
import threading

app = Flask(__name__, static_folder='.')
CORS(app)

MAILCHIMP_API_KEY = os.environ.get("MAILCHIMP_API_KEY")
MAILCHIMP_LIST_ID = os.environ.get("MAILCHIMP_LIST_ID")
MAILCHIMP_DC = os.environ.get("MAILCHIMP_DC", "us6")
BREVO_API_KEY = os.environ.get("BREVO_API_KEY")

def send_welcome_email(to_email):
    if not BREVO_API_KEY:
        print("No BREVO_API_KEY configurada")
        return False

    url = "https://api.brevo.com/v3/smtp/email"
    payload = json.dumps({
        "sender": {"name": "FinanceFlow", "email": "mifinanceflow@gmail.com"},
        "to": [{"email": to_email}],
        "subject": "🎉 ¡Ya estás dentro! Tu acceso gratis a FinanceFlow",
        "htmlContent": """
        <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; background: #0D1117; color: #E6EDF3; padding: 40px; border-radius: 12px;">
          <h1 style="color: #00C896; font-size: 28px;">¡Bienvenido/a a FinanceFlow! 🚀</h1>
          <p style="font-size: 16px; color: #8B949E;">Hola,</p>
          <p style="font-size: 16px;">Gracias por unirte a la lista de espera de <strong style="color: #00C896;">FinanceFlow</strong>.</p>
          <p style="font-size: 16px;">Eres de las primeras personas en apuntarse, lo que significa que cuando lancemos tendrás <strong style="color: #00C896;">3 meses completamente gratis</strong>.</p>
          <div style="background: #161B22; border: 1px solid #30363D; border-radius: 10px; padding: 24px; margin: 30px 0;">
            <h2 style="color: #00C896; font-size: 18px; margin-top: 0;">💡 Mientras tanto, aplica esto hoy:</h2>
            <p style="color: #E6EDF3;"><strong>La regla 50/30/20:</strong></p>
            <ul style="color: #8B949E; line-height: 2;">
              <li><strong style="color: #E6EDF3;">50%</strong> → gastos fijos (renta, comida, transporte)</li>
              <li><strong style="color: #E6EDF3;">30%</strong> → gastos personales (salidas, ropa, ocio)</li>
              <li><strong style="color: #E6EDF3;">20%</strong> → ahorro e inversión</li>
            </ul>
            <p style="color: #8B949E;">Si aplicas solo esto, estarás mejor que el 80% de tus compañeros.</p>
          </div>
          <p style="font-size: 16px;">Te avisamos en cuanto abramos. 🎯</p>
          <p style="font-size: 14px; color: #8B949E;">— El equipo de FinanceFlow</p>
          <hr style="border-color: #30363D; margin: 30px 0;"/>
          <p style="font-size: 12px; color: #8B949E;">Si no te registraste en FinanceFlow, ignora este mensaje.</p>
        </div>
        """
    }).encode('utf-8')

    req = urllib.request.Request(url, data=payload, method='POST')
    req.add_header('Content-Type', 'application/json')
    req.add_header('api-key', BREVO_API_KEY)

    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            print(f"Email enviado a {to_email}")
            return True
    except Exception as e:
        print(f"Error enviando email: {e}")
        return False

@app.route('/')
def index():
    return send_from_directory('.', 'index.html')

@app.route('/subscribe', methods=['POST'])
def subscribe():
    data = request.get_json()
    email = data.get('email', '').strip().lower()

    if not email or '@' not in email:
        return jsonify({'success': False, 'message': 'Email inválido'}), 400

    url = f"https://{MAILCHIMP_DC}.api.mailchimp.com/3.0/lists/{MAILCHIMP_LIST_ID}/members"

    payload = json.dumps({
        "email_address": email,
        "status": "subscribed",
        "tags": ["waitlist", "financeflow"]
    }).encode('utf-8')

    credentials = base64.b64encode(f"user:{MAILCHIMP_API_KEY}".encode()).decode()

    req = urllib.request.Request(url, data=payload, method='POST')
    req.add_header('Content-Type', 'application/json')
    req.add_header('Authorization', f'Basic {credentials}')

    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            threading.Thread(target=send_welcome_email, args=(email,)).start()
            return jsonify({'success': True, 'message': '¡Registrado correctamente!'})
    except urllib.error.HTTPError as e:
        body = json.loads(e.read().decode())
        if body.get('title') == 'Member Exists':
            threading.Thread(target=send_welcome_email, args=(email,)).start()
            return jsonify({'success': True, 'message': '¡Ya estabas en la lista!'})
        return jsonify({'success': False, 'message': 'Error al registrar'}), 400

if __name__ == '__main__':
    app.run(port=int(os.environ.get("PORT", 3456)), debug=False)
