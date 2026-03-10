from flask import Flask
from flask_cors import CORS
from config import Config
from models import db
from routes.households import households_bp
from routes.chat import chat_bp
from services.agent import create_agent


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    CORS(app, resources={
        r"/api/*": {
            "origins": ["http://localhost:3000"],
            "methods": ["GET", "POST", "OPTIONS"],
            "allow_headers": ["Content-Type", "Authorization"],
        }
    })

    db.init_app(app)

    with app.app_context():
        db.create_all()

    create_agent(app)

    app.register_blueprint(households_bp)
    app.register_blueprint(chat_bp)

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(host="0.0.0.0", port=8000, debug=True)
