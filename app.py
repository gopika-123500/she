from flask import Flask, render_template, request, redirect, url_for, session
from flask_sqlalchemy import SQLAlchemy
import datetime, os

app = Flask(__name__)
app.secret_key = "she_secret_key"

basedir = os.path.abspath(os.path.dirname(__file__))
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///" + os.path.join(basedir, "she.db")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db = SQLAlchemy(app)

# ---------- MODELS ----------
class SOSAlert(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_name = db.Column(db.String(80))
    code_entered = db.Column(db.String(10))
    timestamp = db.Column(db.String(50))
    status = db.Column(db.String(50))
    latitude = db.Column(db.String(50))
    longitude = db.Column(db.String(50))

class Contact(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    number = db.Column(db.String(20))

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80))
    password = db.Column(db.String(80))

with app.app_context():
    db.create_all()
    # preload emergency contacts
    if not Contact.query.first():
        default_contacts = [
            ("City Police Station", "100"),
            ("Women Helpline", "1091"),
            ("Ambulance", "108"),
        ]
        for name, number in default_contacts:
            db.session.add(Contact(name=name, number=number))
        db.session.commit()

# ---------- ROUTES ----------
@app.route("/")
def home():
    contacts = Contact.query.all()
    user = session.get("user")
    return render_template("index.html", contacts=contacts, user=user)

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        uname = request.form.get("username")
        pwd = request.form.get("password")
        if uname and pwd:
            db.session.add(User(username=uname, password=pwd))
            db.session.commit()
            session["user"] = uname
            return redirect(url_for("home"))
    return render_template("register.html")

@app.route("/login", methods=["POST"])
def login():
    uname = request.form.get("username")
    pwd = request.form.get("password")
    user = User.query.filter_by(username=uname, password=pwd).first()
    if user:
        session["user"] = uname
    return redirect(url_for("home"))

@app.route("/logout")
def logout():
    session.pop("user", None)
    return redirect(url_for("home"))

@app.route("/add_contact", methods=["POST"])
def add_contact():
    name = request.form.get("contact_name")
    number = request.form.get("contact_number")
    if name and number:
        db.session.add(Contact(name=name, number=number))
        db.session.commit()
    return redirect(url_for("home"))

@app.route("/activate_sos", methods=["POST"])
def activate_sos():
    if not session.get("user"):
        return redirect(url_for("register"))
    name = session.get("user")
    code = request.form.get("code")
    lat = request.form.get("lat")
    lon = request.form.get("lon")
    time_now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    status = "SOS Triggered Successfully!" if code == "333" else "Invalid Code"
    db.session.add(SOSAlert(user_name=name, code_entered=code,
                            timestamp=time_now, status=status,
                            latitude=lat, longitude=lon))
    db.session.commit()
    return render_template("sos.html", name=name, status=status,
                           time=time_now, lat=lat, lon=lon)

@app.route("/alerts")
def view_alerts():
    alerts = SOSAlert.query.order_by(SOSAlert.id.desc()).all()
    contacts = Contact.query.all()
    users = User.query.all()
    return render_template("alerts.html", alerts=alerts, contacts=contacts, users=users)

if __name__ == "__main__":
    app.run(debug=True)
