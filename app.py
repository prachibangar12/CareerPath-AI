from flask import Flask, render_template, request, redirect, url_for, flash, session
import pymysql
import bcrypt
import os
import time
import csv
import re
import pymupdf

from werkzeug.utils import secure_filename
from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ENV_PATH = os.path.join(BASE_DIR, ".env")

load_dotenv(ENV_PATH, override=True)

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY")

# ============================================================
# FOLDERS
# ============================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
DATA_FOLDER = os.path.join(BASE_DIR, "data")

CAREER_DATA_FILE = os.path.join(
    DATA_FOLDER,
    "career_data.csv"
)

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

# Maximum upload size = 10 MB
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024

# Create folders if they don't exist
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(DATA_FOLDER, exist_ok=True)


# ============================================================
# MYSQL DATABASE CONNECTION
# ============================================================


def get_db_connection():
    connection = pymysql.connect(
        host=os.getenv("DB_HOST"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME"),
        cursorclass=pymysql.cursors.DictCursor
    )
    return connection



# ============================================================
# HOME
# ============================================================

@app.route("/")
def home():

    if "user_id" in session:
        return redirect(url_for("dashboard"))

    return redirect(url_for("login"))


# ============================================================
# REGISTER
# ============================================================

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get(
            "confirm_password",
            ""
        )

        # Check empty fields
        if not name or not email or not password or not confirm_password:

            flash(
                "Please fill in all fields.",
                "danger"
            )

            return redirect(url_for("register"))

        # Check password
        if password != confirm_password:

            flash(
                "Passwords do not match.",
                "danger"
            )

            return redirect(url_for("register"))

        # Minimum password length
        if len(password) < 6:

            flash(
                "Password must contain at least 6 characters.",
                "danger"
            )

            return redirect(url_for("register"))

        connection = get_db_connection()

        try:

            with connection.cursor() as cursor:

                # Check whether email already exists
                cursor.execute(
                    """
                    SELECT user_id
                    FROM users
                    WHERE email = %s
                    """,
                    (email,)
                )

                existing_user = cursor.fetchone()

                if existing_user:

                    flash(
                        "An account with this email already exists.",
                        "warning"
                    )

                    return redirect(
                        url_for("register")
                    )

                # Hash password
                hashed_password = bcrypt.hashpw(
                    password.encode("utf-8"),
                    bcrypt.gensalt()
                )

                # Insert user
                cursor.execute(
                    """
                    INSERT INTO users
                    (name, email, password)
                    VALUES (%s, %s, %s)
                    """,
                    (
                        name,
                        email,
                        hashed_password.decode("utf-8")
                    )
                )

                connection.commit()

                flash(
                    "Registration successful! You can now login.",
                    "success"
                )

                return redirect(
                    url_for("login")
                )

        except Exception as e:

            connection.rollback()

            print(
                "Registration Database Error:",
                repr(e)
            )

            flash(
                "Something went wrong. Please try again.",
                "danger"
            )

        finally:

            connection.close()

    return render_template(
        "register.html"
    )


# ============================================================
# LOGIN
# ============================================================

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get(
            "email",
            ""
        ).strip().lower()

        password = request.form.get(
            "password",
            ""
        )

        connection = get_db_connection()

        try:

            with connection.cursor() as cursor:

                cursor.execute(
                    """
                    SELECT
                        user_id,
                        name,
                        email,
                        password
                    FROM users
                    WHERE email = %s
                    """,
                    (email,)
                )

                user = cursor.fetchone()

            if user:

                password_match = bcrypt.checkpw(
                    password.encode("utf-8"),
                    user["password"].encode("utf-8")
                )

                if password_match:

                    session["user_id"] = user["user_id"]
                    session["user_name"] = user["name"]
                    session["user_email"] = user["email"]

                    return redirect(
                        url_for("dashboard")
                    )

            flash(
                "Invalid email or password.",
                "danger"
            )

        except Exception as e:

            print(
                "Login Error:",
                repr(e)
            )

            flash(
                "Something went wrong. Please try again.",
                "danger"
            )

        finally:

            connection.close()

    return render_template(
        "login.html"
    )


# ============================================================
# DASHBOARD
# ============================================================

@app.route("/dashboard")
def dashboard():

    if "user_id" not in session:

        return redirect(
            url_for("login")
        )

    return render_template(
        "dashboard.html",
        name=session["user_name"]
    )


# ============================================================
# RESUME UPLOAD
# ============================================================

@app.route(
    "/upload-resume",
    methods=["GET", "POST"]
)
def upload_resume():

    # User must be logged in
    if "user_id" not in session:

        return redirect(
            url_for("login")
        )

    if request.method == "POST":

        print("\n")
        print("=" * 55)
        print("RESUME UPLOAD STARTED")
        print("=" * 55)

        # ----------------------------------------------------
        # Get uploaded file
        # ----------------------------------------------------

        file = request.files.get("resume")

        if not file or file.filename == "":

            flash(
                "Please select a resume.",
                "danger"
            )

            return redirect(
                url_for("upload_resume")
            )

        print(
            "1. File received:",
            file.filename
        )

        # ----------------------------------------------------
        # Validate PDF
        # ----------------------------------------------------

        original_filename = secure_filename(
            file.filename
        )

        if not original_filename.lower().endswith(".pdf"):

            flash(
                "Only PDF files are allowed.",
                "danger"
            )

            return redirect(
                url_for("upload_resume")
            )

        print(
            "2. PDF validated"
        )

        file_path = None

        try:

            # ------------------------------------------------
            # Create unique filename
            # ------------------------------------------------

            timestamp = int(
                time.time()
            )

            stored_filename = (
                f"{session['user_id']}_"
                f"{timestamp}_"
                f"{original_filename}"
            )

            file_path = os.path.join(
                app.config["UPLOAD_FOLDER"],
                stored_filename
            )

            # ------------------------------------------------
            # Save PDF
            # ------------------------------------------------

            file.save(file_path)

            print(
                "3. PDF saved:",
                file_path
            )

            # ------------------------------------------------
            # Open PDF
            # ------------------------------------------------

            document = pymupdf.open(
                file_path
            )

            print(
                "4. PDF opened successfully"
            )

            # ------------------------------------------------
            # Extract text
            # ------------------------------------------------

            resume_text = ""

            for page in document:

                resume_text += page.get_text()

            document.close()

            print(
                "5. Extracted characters:",
                len(resume_text)
            )

            # ------------------------------------------------
            # Check extracted text
            # ------------------------------------------------

            if not resume_text.strip():

                if os.path.exists(file_path):

                    os.remove(file_path)

                flash(
                    "Could not extract text from this PDF. "
                    "Please upload a text-based resume.",
                    "warning"
                )

                return redirect(
                    url_for("upload_resume")
                )

            # ------------------------------------------------
            # Save resume in MySQL
            # ------------------------------------------------

            print(
                "6. Connecting to MySQL..."
            )

            connection = get_db_connection()

            try:

                with connection.cursor() as cursor:

                    print(
                        "7. Inserting resume into database..."
                    )

                    cursor.execute(
                        """
                        INSERT INTO resumes
                        (
                            user_id,
                            file_name,
                            resume_text
                        )
                        VALUES (%s, %s, %s)
                        """,
                        (
                            session["user_id"],
                            original_filename,
                            resume_text
                        )
                    )

                connection.commit()

                print(
                    "8. Resume inserted successfully"
                )

            except Exception as e:

                connection.rollback()

                print(
                    "DATABASE ERROR:",
                    repr(e)
                )

                if os.path.exists(file_path):

                    os.remove(file_path)

                flash(
                    "Resume could not be saved. "
                    "Check the terminal.",
                    "danger"
                )

                return redirect(
                    url_for("upload_resume")
                )

            finally:

                connection.close()

            print(
                "=" * 55
            )

            print(
                "RESUME UPLOAD SUCCESS"
            )

            print(
                "=" * 55
            )

            # Go directly to recommendations
            return redirect(
                url_for("recommendations")
            )

        except Exception as e:

            print(
                "\n"
                + "=" * 55
            )

            print(
                "RESUME PROCESSING ERROR"
            )

            print(
                "ERROR TYPE:",
                type(e).__name__
            )

            print(
                "ERROR:",
                repr(e)
            )

            print(
                "=" * 55
            )

            if (
                file_path
                and os.path.exists(file_path)
            ):

                os.remove(file_path)

            flash(
                "Unable to process the resume. "
                "Please check the terminal.",
                "danger"
            )

            return redirect(
                url_for("upload_resume")
            )

    return render_template(
        "upload_resume.html"
    )


# ============================================================
# LOAD CAREER DATASET
# ============================================================

def load_career_data():

    careers = []

    try:

        with open(
            CAREER_DATA_FILE,
            "r",
            encoding="utf-8"
        ) as file:

            reader = csv.DictReader(file)

            for row in reader:

                careers.append(row)

    except FileNotFoundError:

        print(
            "ERROR: career_data.csv not found at:"
        )

        print(
            CAREER_DATA_FILE
        )

    except Exception as e:

        print(
            "Career Dataset Error:",
            repr(e)
        )

    return careers


# ============================================================
# EXTRACT SKILLS FROM RESUME
# ============================================================

def extract_skills(resume_text):

    text = resume_text.lower()

    careers = load_career_data()

    all_skills = set()

    # Get all skills from dataset
    for career in careers:

        skills = career.get(
            "skills",
            ""
        ).split(",")

        for skill in skills:

            skill = skill.strip().lower()

            if skill:

                all_skills.add(skill)

    detected_skills = []

    # Search skills in resume
    for skill in all_skills:

        pattern = (
            r"(?<![a-zA-Z])"
            + re.escape(skill)
            + r"(?![a-zA-Z])"
        )

        if re.search(
            pattern,
            text
        ):

            detected_skills.append(
                skill
            )

    return sorted(
        detected_skills
    )


# ============================================================
# CAREER RECOMMENDATION ENGINE
# ============================================================

def generate_recommendations(
    detected_skills
):

    careers = load_career_data()

    recommendations = []

    detected_set = set(
        skill.lower()
        for skill in detected_skills
    )

    for career in careers:

        career_name = career.get(
            "career",
            "Unknown Career"
        )

        required_skills = [
            skill.strip().lower()
            for skill in career.get(
                "skills",
                ""
            ).split(",")
            if skill.strip()
        ]

        # Matching skills
        matching_skills = [
            skill
            for skill in required_skills
            if skill in detected_set
        ]

        # Missing skills
        missing_skills = [
            skill
            for skill in required_skills
            if skill not in detected_set
        ]

        # Calculate percentage
        if required_skills:

            score = (
                len(matching_skills)
                /
                len(required_skills)
            ) * 100

        else:

            score = 0

        # Job roles
        job_roles = [
            role.strip()
            for role in career.get(
                "job_roles",
                ""
            ).split(",")
            if role.strip()
        ]

        recommendations.append(
            {
                "career": career_name,

                "description":
                    career.get(
                        "description",
                        ""
                    ),

                "job_roles":
                    job_roles,

                "required_skills":
                    required_skills,

                "matching_skills":
                    matching_skills,

                "missing_skills":
                    missing_skills,

                "score":
                    round(score)
            }
        )

    # Sort highest match first
    recommendations.sort(
        key=lambda x: x["score"],
        reverse=True
    )

    return recommendations


# ============================================================
# RECOMMENDATIONS PAGE
# ============================================================

@app.route("/recommendations")
def recommendations():

    # Login required
    if "user_id" not in session:

        return redirect(
            url_for("login")
        )

    connection = get_db_connection()

    resume = None

    try:

        with connection.cursor() as cursor:

            # Get latest resume of logged-in user
            cursor.execute(
                """
                SELECT
                    resume_id,
                    user_id,
                    file_name,
                    resume_text,
                    uploaded_at
                FROM resumes
                WHERE user_id = %s
                ORDER BY resume_id DESC
                LIMIT 1
                """,
                (
                    session["user_id"],
                )
            )

            resume = cursor.fetchone()

    except Exception as e:

        print(
            "Recommendation Database Error:",
            repr(e)
        )

        flash(
            "Unable to load your resume.",
            "danger"
        )

        return redirect(
            url_for("dashboard")
        )

    finally:

        connection.close()

    # No resume found
    if not resume:

        flash(
            "Please upload your resume first.",
            "warning"
        )

        return redirect(
            url_for("upload_resume")
        )

    # --------------------------------------------------------
    # Extract skills
    # --------------------------------------------------------

    detected_skills = extract_skills(
        resume["resume_text"]
    )

    print(
        "Detected Skills:",
        detected_skills
    )

    # --------------------------------------------------------
    # Generate recommendations
    # --------------------------------------------------------

    all_recommendations = generate_recommendations(
        detected_skills
    )

    # Top 3
    top_recommendations = (
        all_recommendations[:3]
    )

    return render_template(
        "recommendations.html",

        name=session["user_name"],

        resume=resume,

        detected_skills=detected_skills,

        recommendations=top_recommendations
    )

@app.route("/jobs")
def jobs():
    if "user_id" not in session:
        return redirect(url_for("login"))

    resume = None
    recommendations = []

    connection = get_db_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT file_name, resume_text
                FROM resumes
                WHERE user_id = %s
                ORDER BY uploaded_at DESC
                LIMIT 1
            """, (session["user_id"],))

            resume = cursor.fetchone()

    finally:
        connection.close()

    if resume:
        detected_skills = extract_skills(resume["resume_text"])
        recommendations = generate_recommendations(detected_skills)[:3]

    return render_template(
        "jobs.html",
        name=session["user_name"],
        recommendations=recommendations
    )
# ============================================================
# LOGOUT
# ============================================================

@app.route("/logout")
def logout():

    session.clear()

    flash(
        "You have been logged out.",
        "success"
    )

    return redirect(
        url_for("login")
    )


# ============================================================
# RUN APPLICATION
# ============================================================

if __name__ == "__main__":

    app.run(
        debug=True
    )