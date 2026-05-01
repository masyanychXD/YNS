from flask import Flask, render_template, request, jsonify, session
from flask_login import LoginManager, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
import jwt
from datetime import datetime, timedelta

app = Flask(__name__)
app.config["SECRET_KEY"] = "herzen_volunteer_2024_secret_key"
login_manager = LoginManager()
login_manager.init_app(app)


@app.route("/api/auth/register", methods=["POST"])
def register():
    data = request.json
    return jsonify({"status": "success"})


@app.route("/api/events", methods=["GET"])
def get_events():
    event_service = EventService(db_session)
    events = event_service.get_available_events()
    return jsonify([event.to_dict() for event in events])


@app.route("/api/events/<int:event_id>/register", methods=["POST"])
@login_required
def register_for_event(event_id):
    volunteer = get_current_volunteer()
    result = volunteer.register_for_event(event_id, db_session)
    return jsonify({"success": result})


if __name__ == "__main__":
    app.run(debug=True)
