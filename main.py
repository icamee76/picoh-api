from flask import Flask, request, jsonify
from flask_cors import CORS
from picoh import picoh
import threading
import time
import ssl
from gtts import gTTS
import os
import subprocess
from playsound import playsound
import tempfile
import random

app = Flask(__name__, static_folder='static')
CORS(app)

# Variables pour l'animation
animation_running = False
animation_thread = None

MOTOR_NAMES = {
    "HEADNOD": 0,
    "HEADTURN": 1,
    "EYETURN": 2,
    "LIDBLINK": 3,
    "TOPLIP": 4,
    "BOTTOMLIP": 5,
    "EYETILT": 6,
    "HEADROLL": 7
}

if __name__ == '__main__':
    
    # Position de départ : tête droite et en face (sans utiliser picoh.reset() qui ferme la connexion)
    for x in range(len(picoh.restPos) - 1, -1, -1):
        picoh.move(x, picoh.restPos[x])
        time.sleep(0.1)
    time.sleep(0.5)
    
    # Annoncer que l'API est prête
    try:
        # Essayer avec gTTS (nécessite internet)
        tts = gTTS(text="Picoh API ready!", lang='en')
        audio_file = os.path.join(tempfile.gettempdir(), f"picoh_ready_{random.randint(10000, 99999)}.mp3")
        tts.save(audio_file)
        
        # Jouer le son dans un thread pour pouvoir bouger les lèvres en même temps
        def play_sound():
            if os.name == 'nt':
                from playsound import playsound
                playsound(audio_file)
            else:
                subprocess.run(["mpg123", "-g", "200", "-q", audio_file])
            
        t = threading.Thread(target=play_sound)
        t.start()
        
        while t.is_alive():
            # Bouger les lèvres (moteur 5 = BOTTOMLIP) aléatoirement pour la synchronisation
            picoh.move(5, random.randint(2, 8), 6)
            time.sleep(0.15)
        # Remettre la bouche en position initiale (fermée)
        picoh.move(5, 5, 5)
        
        # Nettoyer
        os.remove(audio_file)
        
    except Exception as e:
        # Si pas d'internet, utiliser la voix locale de Picoh
        print(f"gTTS unavailable ({e}), using local voice")
        picoh.say("No internet connection. Using local voice instead.")
        # Configuration SSL
    

@app.route('/health', methods=['GET'])
def health():
    return jsonify({"status": "ok", "message": "Picoh API is running"}), 200

@app.route('/picoh/reset', methods=['POST'])
def reset():
    try:
        for x in range(len(picoh.restPos) - 1, -1, -1):
            picoh.move(x, picoh.restPos[x])
            time.sleep(0.1)
        return jsonify({"status": "success", "message": "Picoh réinitialisé"}), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/picoh/say', methods=['POST'])
def say():
    try:
        data = request.json
        text = data.get('text', '')
        lang = data.get('lang', 'fr')
        
        if not text:
            return jsonify({"status": "error", "message": "No text provided"}), 400
        
        try:
            # Essayer avec gTTS (nécessite internet)
            tts = gTTS(text=text, lang=lang)
            audio_file = os.path.join(tempfile.gettempdir(), f"picoh_speech_{random.randint(10000, 99999)}.mp3")
            tts.save(audio_file)
            
            # Jouer le son dans un thread
            def play_sound():
                if os.name == 'nt':
                    from playsound import playsound
                    playsound(audio_file)
                else:
                    subprocess.run(["mpg123", "-g", "200", "-q", audio_file])
                
            t = threading.Thread(target=play_sound)
            t.start()
            
            while t.is_alive():
                # Bouger les lèvres (moteur 5 = BOTTOMLIP) aléatoirement pour la synchronisation
                picoh.move(5, random.randint(2, 8), 6)
                time.sleep(0.15)
            # Remettre la bouche en position initiale (fermée)
            picoh.move(5, 5, 5)
            
            # Nettoyer les fichiers
            os.remove(audio_file)
            
        except Exception as e:
            # Si pas d'internet, utiliser la voix locale de Picoh
            print(f"gTTS unavailable ({e}), using local voice")
            picoh.say(text)
        
        return jsonify({
            "status": "success", 
            "message": f"Picoh said: '{text}' in {lang}"
        }), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/picoh/move', methods=['POST'])
def move():
    data = request.get_json()
    motor = data.get('motor')
    position = data.get('position')
    speed = data.get('speed', 5)
    
    if motor is None or position is None:
        return jsonify({"status": "error", "message": "Paramètres manquants"}), 400
        
    # Convertir le nom du moteur en ID entier si c'est une chaîne
    if isinstance(motor, str):
        motor_name = motor.upper()
        if motor_name in MOTOR_NAMES:
            motor_id = MOTOR_NAMES[motor_name]
        else:
            return jsonify({"status": "error", "message": f"Moteur inconnu: {motor}. Noms valides: {list(MOTOR_NAMES.keys())}"}), 400
    else:
        try:
            motor_id = int(motor)
        except (TypeError, ValueError):
            return jsonify({"status": "error", "message": "Format de moteur invalide"}), 400
    
    # Validation: moteur 0-7, position 0-10, vitesse 0-10
    if not (0 <= motor_id <= 7):
        return jsonify({"status": "error", "message": "L'ID du moteur doit être entre 0 et 7"}), 400
    try:
        position = int(position)
        speed = int(speed)
    except (TypeError, ValueError):
        return jsonify({"status": "error", "message": "Position et vitesse doivent être des nombres entiers"}), 400
        
    if not (0 <= position <= 10):
        return jsonify({"status": "error", "message": "Position doit être entre 0 et 10"}), 400
    if not (0 <= speed <= 10):
        return jsonify({"status": "error", "message": "Vitesse doit être entre 0 et 10"}), 400
    
    try:
        picoh.move(motor_id, position, speed)
        return jsonify({"status": "success", "message": f"Moteur {motor} ({motor_id}) déplacé à {position}"}), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/picoh/eyes/shape', methods=['POST'])
def set_eye_shape():
    data = request.get_json()
    right = data.get('right')
    left = data.get('left', right)
    
    try:
        picoh.setEyeShape(right, left)
        return jsonify({"status": "success", "message": f"Yeux: {right}, {left}"}), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/picoh/eyes/brightness', methods=['POST'])
def set_brightness():
    data = request.get_json()
    brightness = data.get('brightness')
    
    # Validation: luminosité 0-10
    if brightness is None or not (0 <= brightness <= 10):
        return jsonify({"status": "error", "message": "Luminosité doit être entre 0 et 10"}), 400
    
    try:
        picoh.setEyeBrightness(brightness)
        return jsonify({"status": "success", "message": f"Luminosité: {brightness}"}), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/picoh/base/color', methods=['POST'])
def set_base_color():
    data = request.get_json()
    r = data.get('r', 0)
    g = data.get('g', 0)
    b = data.get('b', 0)
    
    # Validation: couleurs 0-10
    if not (0 <= r <= 10 and 0 <= g <= 10 and 0 <= b <= 10):
        return jsonify({"status": "error", "message": "Couleurs doivent être entre 0 et 10"}), 400
    
    try:
        picoh.setBaseColour(r, g, b)
        return jsonify({"status": "success", "message": f"Couleur: R={r}, G={g}, B={b}"}), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

def animation_loop():
    global animation_running
    while animation_running:
        try:
            picoh.move(0, 5, 3)
            time.sleep(1)
            picoh.move(2, 5, 3)
            time.sleep(1)
            picoh.move(0, 3, 3)
            time.sleep(1)
            picoh.move(2, 3, 3)
            time.sleep(1)
        except Exception as e:
            print(f"Erreur animation: {e}")
            break

@app.route('/picoh/animation/start', methods=['POST'])
def start_animation():
    global animation_running, animation_thread
    
    if animation_running:
        return jsonify({"status": "warning", "message": "Animation en cours"}), 200
    
    animation_running = True
    animation_thread = threading.Thread(target=animation_loop, daemon=True)
    animation_thread.start()
    
    return jsonify({"status": "success", "message": "Animation démarrée"}), 200

@app.route('/picoh/animation/stop', methods=['POST'])
def stop_animation():
    global animation_running
    animation_running = False
    time.sleep(0.5)
    
    try:
        for x in range(len(picoh.restPos) - 1, -1, -1):
            picoh.move(x, picoh.restPos[x])
            time.sleep(0.1)
        return jsonify({"status": "success", "message": "Animation arrêtée"}), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/')
def index():
    return app.send_static_file('index.html')

if __name__ == '__main__':
    #ssl_context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    #ssl_context.load_cert_chain('certs/cert.pem', 'certs/key.pem')
    
    app.run(
        host='0.0.0.0',
        port=5002,
        debug=True,
        use_reloader=False, # Désactive le reloader pour éviter les conflits de port COM
    #    ssl_context=ssl_context
    )