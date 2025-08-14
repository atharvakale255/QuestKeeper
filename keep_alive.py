from flask import Flask
from threading import Thread
import time

app = Flask('')

@app.route('/')
def home():
    return "discord bot running"

def run():
    try:
        app.run(host='0.0.0.0', port=5000, debug=False, use_reloader=False)
    except Exception as e:
        print(f"Flask server error: {e}")

def keep_alive():
    t = Thread(target=run)
    t.daemon = True
    t.start()
    # Give Flask time to start
    time.sleep(2)
