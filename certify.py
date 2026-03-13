from flask import Flask, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS
import uuid
import pandas as pd

app = Flask(__name__)
CORS(app)

# DATABASE CONFIG
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///certify.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# -----------------------------
# DATABASE MODELS
# -----------------------------

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    email = db.Column(db.String(120), unique=True)
    password = db.Column(db.String(200))
    role = db.Column(db.String(50))


class Student(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer)
    college = db.Column(db.String(200))
    department = db.Column(db.String(200))
    skills = db.Column(db.String(500))


class Enterprise(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer)
    company_name = db.Column(db.String(200))


class HRAdmin(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer)
    admin_id = db.Column(db.String(100))
    organization = db.Column(db.String(200))


class Certificate(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer)
    title = db.Column(db.String(200))
    issuer = db.Column(db.String(200))
    issue_date = db.Column(db.String(100))
    verification_code = db.Column(db.String(100), unique=True)
    blockchain_hash = db.Column(db.String(200))
    status = db.Column(db.String(100), default="verified")


# -----------------------------
# HOME
# -----------------------------

@app.route("/")
def home():
    return jsonify({"message": "Certify Backend Running"})


# -----------------------------
# REGISTER
# -----------------------------

@app.route("/register", methods=["POST"])
def register():

    data = request.json

    user = User(
        name=data["name"],
        email=data["email"],
        password=data["password"],
        role=data["role"]
    )

    db.session.add(user)
    db.session.commit()

    if data["role"] == "student":

        student = Student(
            user_id=user.id,
            college=data.get("college"),
            department=data.get("department"),
            skills=data.get("skills")
        )

        db.session.add(student)

    elif data["role"] == "enterprise":

        enterprise = Enterprise(
            user_id=user.id,
            company_name=data.get("company_name")
        )

        db.session.add(enterprise)

    elif data["role"] == "hr":

        hr = HRAdmin(
            user_id=user.id,
            admin_id=data.get("admin_id"),
            organization=data.get("organization")
        )

        db.session.add(hr)

    db.session.commit()

    return jsonify({"message": "User registered successfully"})


# -----------------------------
# LOGIN
# -----------------------------

@app.route("/login", methods=["POST"])
def login():

    data = request.json

    user = User.query.filter_by(email=data["email"]).first()

    if not user:
        return jsonify({"error": "User not found"}), 404

    if user.password != data["password"]:
        return jsonify({"error": "Wrong password"}), 401

    return jsonify({
        "message": "Login successful",
        "user_id": user.id,
        "role": user.role
    })


# -----------------------------
# ISSUE CERTIFICATE (HR)
# -----------------------------

@app.route("/issue-certificate", methods=["POST"])
def issue_certificate():

    data = request.json

    code = str(uuid.uuid4())[:10]

    cert = Certificate(
        student_id=data["student_id"],
        title=data["title"],
        issuer=data["issuer"],
        issue_date=data["issue_date"],
        verification_code=code,
        blockchain_hash="pending"
    )

    db.session.add(cert)
    db.session.commit()

    return jsonify({
        "message": "Certificate issued",
        "verification_code": code
    })


# -----------------------------
# VERIFY CERTIFICATE
# -----------------------------

@app.route("/verify/<code>", methods=["GET"])
def verify_certificate(code):

    cert = Certificate.query.filter_by(
        verification_code=code
    ).first()

    if not cert:
        return jsonify({"valid": False})

    return jsonify({
        "valid": True,
        "title": cert.title,
        "issuer": cert.issuer,
        "date": cert.issue_date
    })


# -----------------------------
# STUDENT CERTIFICATES
# -----------------------------

@app.route("/student-certificates/<student_id>")
def student_certificates(student_id):

    certs = Certificate.query.filter_by(
        student_id=student_id
    ).all()

    result = []

    for c in certs:
        result.append({
            "title": c.title,
            "issuer": c.issuer,
            "date": c.issue_date,
            "code": c.verification_code
        })

    return jsonify(result)


# -----------------------------
# CSV UPLOAD FOR HR
# -----------------------------

@app.route("/upload-csv", methods=["POST"])
def upload_csv():

    file = request.files["file"]

    df = pd.read_csv(file)

    for _, row in df.iterrows():

        code = str(uuid.uuid4())[:10]

        cert = Certificate(
            student_id=row["student_id"],
            title=row["title"],
            issuer=row["issuer"],
            issue_date=row["date"],
            verification_code=code
        )

        db.session.add(cert)

    db.session.commit()

    return jsonify({"message": "CSV uploaded successfully"})


# -----------------------------
# START SERVER
# -----------------------------

if __name__ == "__main__":

    with app.app_context():
        db.create_all()

    app.run(debug=True)