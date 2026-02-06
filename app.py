from datetime import datetime
import os
from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import Enum as SAEnum, inspect
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv

# Configuration
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))
DEFAULT_SQLITE = f"sqlite:///{os.path.join(BASE_DIR, 'app.db')}"
def build_db_url():
    url = os.environ.get("DATABASE_URL")
    if url:
        return url
    host = os.environ.get("DB_HOST")
    name = os.environ.get("DB_NAME")
    user = os.environ.get("DB_USER")
    password = os.environ.get("DB_PASS", "")
    port = os.environ.get("DB_PORT", "3306")
    if host and name and user:
        return f"mysql+pymysql://{user}:{password}@{host}:{port}/{name}?charset=utf8mb4"
    return DEFAULT_SQLITE
DATABASE_URL = build_db_url()
print(f" * Connecting to database: {DATABASE_URL.split('@')[-1] if '@' in DATABASE_URL else DATABASE_URL}")

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "change-me-dev")
app.config["SQLALCHEMY_DATABASE_URI"] = DATABASE_URL
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

# Models
class User(db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    phone = db.Column(db.String(30))
    address = db.Column(db.String(255))
    role = db.Column(db.String(20), nullable=False, default="user")  # user | lawyer | admin
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(20), default="active")

    def set_password(self, password: str):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)


class LawyerProfile(db.Model):
    __tablename__ = "lawyer_profiles"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    specialization = db.Column(db.String(120), nullable=False)
    experience_years = db.Column(db.Integer, default=0)
    bio = db.Column(db.Text)
    contact = db.Column(db.String(120))
    bar_council_id = db.Column(db.String(120))
    office_address = db.Column(db.String(255))
    verified_status = db.Column(db.String(20), default="pending")  # pending | approved | rejected
    availability_note = db.Column(db.String(255))
    rating_avg = db.Column(db.Float, default=0.0)
    rating_count = db.Column(db.Integer, default=0)

    user = db.relationship("User", backref=db.backref("lawyer_profile", uselist=False))


class Law(db.Model):
    __tablename__ = "laws"
    id = db.Column(db.Integer, primary_key=True)
    section_number = db.Column(db.String(50), nullable=False)
    keywords = db.Column(db.String(255))
    description = db.Column(db.Text, nullable=False)


class Court(db.Model):
    __tablename__ = "courts"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    area = db.Column(db.String(120))
    address = db.Column(db.String(255))
    contact = db.Column(db.String(120))


class Booking(db.Model):
    __tablename__ = "bookings"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    lawyer_id = db.Column(db.Integer, db.ForeignKey("lawyer_profiles.id"), nullable=False)
    case_type = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text)
    status = db.Column(db.String(20), default="pending")  # pending | accepted | rejected | completed | cancelled
    scheduled_at = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship("User", backref="bookings", foreign_keys=[user_id])
    lawyer = db.relationship("LawyerProfile", backref="bookings", foreign_keys=[lawyer_id])


class CaseUpdate(db.Model):
    __tablename__ = "case_updates"
    id = db.Column(db.Integer, primary_key=True)
    booking_id = db.Column(db.Integer, db.ForeignKey("bookings.id"), nullable=False)
    status = db.Column(db.String(20), nullable=False)
    note = db.Column(db.Text)
    updated_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow)

    booking = db.relationship("Booking", backref="updates")
    updater = db.relationship("User")


class Rating(db.Model):
    __tablename__ = "ratings"
    id = db.Column(db.Integer, primary_key=True)
    booking_id = db.Column(db.Integer, db.ForeignKey("bookings.id"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    lawyer_id = db.Column(db.Integer, db.ForeignKey("lawyer_profiles.id"), nullable=False)
    stars = db.Column(db.Integer, nullable=False)  # 1-5
    feedback = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    booking = db.relationship("Booking")
    user = db.relationship("User")
    lawyer = db.relationship("LawyerProfile")


# Helpers
def current_user():
    uid = session.get("user_id")
    if not uid:
        return None
    return User.query.get(uid)


def login_required(role=None):
    def decorator(fn):
        def wrapper(*args, **kwargs):
            user = current_user()
            if not user:
                flash("Please login to continue.", "warning")
                return redirect(url_for("login"))
            if role and user.role != role:
                flash("Unauthorized", "danger")
                return redirect(url_for("index"))
            return fn(*args, **kwargs)
        wrapper.__name__ = fn.__name__
        return wrapper
    return decorator


# Routes
@app.route("/")
def index():
    user = current_user()
    return render_template("index.html", user=user)


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        role = request.form.get("role", "user")
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip()
        address = request.form.get("address", "").strip()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")

        if not name or not email or not password:
            flash("Name, email and password are required.", "danger")
            return redirect(url_for("register"))
        if password != confirm:
            flash("Passwords do not match.", "danger")
            return redirect(url_for("register"))

        if User.query.filter_by(email=email).first():
            flash("Email already registered.", "warning")
            return redirect(url_for("register"))

        user = User(name=name, email=email, phone=phone, address=address, role=role)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()

        if role == "lawyer":
            specialization = request.form.get("specialization", "").strip() or "General"
            experience_years = int(request.form.get("experience_years", "0") or 0)
            bar_council_id = request.form.get("bar_council_id", "").strip()
            office_address = request.form.get("office_address", "").strip()
            profile = LawyerProfile(
                user_id=user.id,
                specialization=specialization,
                experience_years=experience_years,
                bar_council_id=bar_council_id,
                office_address=office_address,
                verified_status="pending",
            )
            db.session.add(profile)
            db.session.commit()

        flash("Registration successful. Please login.", "success")
        return redirect(url_for("login"))
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = User.query.filter_by(email=email).first()
        if not user or not user.check_password(password):
            flash("Invalid credentials.", "danger")
            return redirect(url_for("login"))
        session["user_id"] = user.id
        flash("Logged in successfully.", "success")
        if user.role == "user":
            return redirect(url_for("user_dashboard"))
        elif user.role == "lawyer":
            return redirect(url_for("lawyer_dashboard"))
        else:
            return redirect(url_for("admin_dashboard"))
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.pop("user_id", None)
    flash("Logged out.", "info")
    return redirect(url_for("index"))


@app.route("/lawyers")
def lawyers():
    q = request.args.get("q", "").strip().lower()
    specialization = request.args.get("specialization", "").strip().lower()
    # Show all lawyers by default, with optional filters
    query = LawyerProfile.query
    if q:
        query = query.filter(LawyerProfile.bio.ilike(f"%{q}%"))
    if specialization:
        query = query.filter(LawyerProfile.specialization.ilike(f"%{specialization}%"))
    items = query.order_by(LawyerProfile.rating_avg.desc()).all()
    return render_template("lawyers.html", items=items, q=q, specialization=specialization, user=current_user())

@app.route("/laws")
def laws():
    q = request.args.get("q", "").strip()
    results = []
    if q:
        results = Law.query.filter(
            (Law.section_number.ilike(f"%{q}%")) | (Law.keywords.ilike(f"%{q}%")) | (Law.description.ilike(f"%{q}%"))
        ).all()
    return render_template("laws.html", results=results, q=q, user=current_user())

@app.route("/about")
def about():
    return render_template("about.html", user=current_user())

@app.route("/dashboard")
@login_required(role="user")
def user_dashboard():
    user = current_user()
    active = Booking.query.filter(Booking.user_id == user.id, Booking.status.in_(["pending","accepted"])).count()
    completed = Booking.query.filter(Booking.user_id == user.id, Booking.status == "completed").count()
    recent = Booking.query.filter_by(user_id=user.id).order_by(Booking.created_at.desc()).limit(5).all()
    return render_template("user_dashboard.html", user=user, active=active, completed=completed, recent=recent)

@app.route("/lawyer/dashboard")
@login_required(role="lawyer")
def lawyer_dashboard():
    user = current_user()
    profile = user.lawyer_profile
    pending = Booking.query.filter_by(lawyer_id=profile.id, status="pending").count()
    accepted = Booking.query.filter_by(lawyer_id=profile.id, status="accepted").count()
    completed = Booking.query.filter_by(lawyer_id=profile.id, status="completed").count()
    recent = Booking.query.filter_by(lawyer_id=profile.id).order_by(Booking.created_at.desc()).limit(5).all()
    return render_template("lawyer_dashboard.html", user=user, pending=pending, accepted=accepted, completed=completed, recent=recent)

@app.route("/admin")
@login_required(role="admin")
def admin_dashboard():
    users_count = User.query.filter_by(role="user").count()
    lawyers_pending = LawyerProfile.query.filter_by(verified_status="pending").count()
    lawyers_approved = LawyerProfile.query.filter_by(verified_status="approved").count()
    bookings_total = Booking.query.count()
    return render_template("admin_dashboard.html", users_count=users_count, lawyers_pending=lawyers_pending, lawyers_approved=lawyers_approved, bookings_total=bookings_total, user=current_user())


@app.route("/admin/users")
@login_required(role="admin")
def admin_users():
    """List all users for admin to review."""
    users = User.query.order_by(User.created_at.desc()).all()
    return render_template("admin_users.html", users=users, user=current_user())


@app.route("/admin/users/<int:user_id>/edit", methods=["GET", "POST"])
@login_required(role="admin")
def admin_edit_user(user_id):
    user_obj = User.query.get_or_404(user_id)
    if request.method == "POST":
        user_obj.name = request.form.get("name", "").strip() or user_obj.name
        user_obj.phone = request.form.get("phone", "").strip()
        user_obj.address = request.form.get("address", "").strip()
        user_obj.role = request.form.get("role", user_obj.role)
        user_obj.status = request.form.get("status", user_obj.status)
        new_password = request.form.get("password", "").strip()
        if new_password:
            user_obj.set_password(new_password)
        db.session.commit()
        flash("User updated.", "success")
        return redirect(url_for("admin_users"))
    return render_template("admin_user_edit.html", edit_user=user_obj, user=current_user())


@app.route("/admin/users/<int:user_id>/deactivate", methods=["POST"])
@login_required(role="admin")
def admin_deactivate_user(user_id):
    user_obj = User.query.get_or_404(user_id)
    user_obj.status = "inactive"
    db.session.commit()
    flash("User deactivated.", "info")
    return redirect(url_for("admin_users"))


@app.route("/admin/users/<int:user_id>/activate", methods=["POST"])
@login_required(role="admin")
def admin_activate_user(user_id):
    user_obj = User.query.get_or_404(user_id)
    user_obj.status = "active"
    db.session.commit()
    flash("User activated.", "success")
    return redirect(url_for("admin_users"))


@app.route("/admin/lawyers")
@login_required(role="admin")
def admin_lawyers():
    """List lawyer profiles grouped by status for admin review."""
    pending = LawyerProfile.query.filter_by(verified_status="pending").all()
    approved = LawyerProfile.query.filter_by(verified_status="approved").all()
    rejected = LawyerProfile.query.filter_by(verified_status="rejected").all()
    return render_template(
        "admin_lawyers.html",
        pending=pending,
        approved=approved,
        rejected=rejected,
        user=current_user(),
    )


@app.route("/admin/lawyers/<int:profile_id>/approve", methods=["POST"])
@login_required(role="admin")
def admin_approve_lawyer(profile_id):
    profile = LawyerProfile.query.get_or_404(profile_id)
    profile.verified_status = "approved"
    db.session.commit()
    flash("Lawyer profile approved.", "success")
    return redirect(url_for("admin_lawyers"))


@app.route("/admin/lawyers/<int:profile_id>/reject", methods=["POST"])
@login_required(role="admin")
def admin_reject_lawyer(profile_id):
    profile = LawyerProfile.query.get_or_404(profile_id)
    profile.verified_status = "rejected"
    db.session.commit()
    flash("Lawyer profile rejected.", "info")
    return redirect(url_for("admin_lawyers"))

@app.route("/booking/new", methods=["GET"])
@login_required()
def booking_new():
    user = current_user()
    lawyer_id = int(request.args.get("lawyer_id", "0"))
    lawyer = LawyerProfile.query.get(lawyer_id)
    if not lawyer or lawyer.verified_status != "approved":
        flash("Invalid lawyer.", "danger")
        return redirect(url_for("lawyers"))
    return render_template("booking_new.html", lawyer=lawyer, user=user)


@app.route("/bookings", methods=["GET"])
@login_required()
def my_bookings():
    user = current_user()
    if user.role == "lawyer":
        # Show requests to the lawyer
        profile = user.lawyer_profile
        items = Booking.query.filter_by(lawyer_id=profile.id).order_by(Booking.created_at.desc()).all()
    else:
        items = Booking.query.filter_by(user_id=user.id).order_by(Booking.created_at.desc()).all()
    return render_template("bookings.html", items=items, user=user)


@app.route("/bookings/new", methods=["POST"])
@login_required()
def create_booking():
    user = current_user()
    lawyer_id = int(request.form.get("lawyer_id"))
    case_type = request.form.get("case_type", "").strip()
    description = request.form.get("description", "").strip()

    lawyer = LawyerProfile.query.get(lawyer_id)
    if not lawyer or lawyer.verified_status != "approved":
        flash("Invalid lawyer.", "danger")
        return redirect(url_for("lawyers"))

    booking = Booking(
        user_id=user.id,
        lawyer_id=lawyer.id,
        case_type=case_type or "General",
        description=description,
        status="pending",
    )
    db.session.add(booking)
    db.session.commit()
    flash("Booking request submitted.", "success")
    return redirect(url_for("my_bookings"))


@app.route("/booking/<int:booking_id>/accept", methods=["POST"])
@login_required(role="lawyer")
def accept_booking(booking_id):
    user = current_user()
    booking = Booking.query.get_or_404(booking_id)
    if booking.lawyer.user_id != user.id:
        flash("Unauthorized.", "danger")
        return redirect(url_for("my_bookings"))
    booking.status = "accepted"
    db.session.add(CaseUpdate(booking_id=booking.id, status="accepted", note="Accepted", updated_by=user.id))
    db.session.commit()
    flash("Booking accepted.", "success")
    return redirect(url_for("my_bookings"))


@app.route("/booking/<int:booking_id>/reject", methods=["POST"])
@login_required(role="lawyer")
def reject_booking(booking_id):
    user = current_user()
    booking = Booking.query.get_or_404(booking_id)
    if booking.lawyer.user_id != user.id:
        flash("Unauthorized.", "danger")
        return redirect(url_for("my_bookings"))
    booking.status = "rejected"
    db.session.add(CaseUpdate(booking_id=booking.id, status="rejected", note="Rejected", updated_by=user.id))
    db.session.commit()
    flash("Booking rejected.", "info")
    return redirect(url_for("my_bookings"))


@app.route("/booking/<int:booking_id>/complete", methods=["POST"])
@login_required(role="lawyer")
def complete_booking(booking_id):
    user = current_user()
    booking = Booking.query.get_or_404(booking_id)
    if booking.lawyer.user_id != user.id:
        flash("Unauthorized.", "danger")
        return redirect(url_for("my_bookings"))
    booking.status = "completed"
    db.session.add(CaseUpdate(booking_id=booking.id, status="completed", note="Completed", updated_by=user.id))
    db.session.commit()
    flash("Case marked as completed.", "success")
    return redirect(url_for("my_bookings"))


@app.route("/rating/<int:booking_id>", methods=["POST"])
@login_required()
def rate_lawyer(booking_id):
    user = current_user()
    booking = Booking.query.get_or_404(booking_id)
    if booking.user_id != user.id or booking.status != "completed":
        flash("You can rate only your completed cases.", "danger")
        return redirect(url_for("my_bookings"))
    # prevent multiple ratings per booking
    if Rating.query.filter_by(booking_id=booking.id).first():
        flash("Already rated.", "info")
        return redirect(url_for("my_bookings"))
    stars = int(request.form.get("stars", "5"))
    feedback = request.form.get("feedback", "").strip()
    rating = Rating(
        booking_id=booking.id,
        user_id=user.id,
        lawyer_id=booking.lawyer_id,
        stars=max(1, min(5, stars)),
        feedback=feedback,
    )
    db.session.add(rating)
    # update lawyer aggregate
    lawyer = booking.lawyer
    lawyer.rating_count += 1
    lawyer.rating_avg = ((lawyer.rating_avg * (lawyer.rating_count - 1)) + rating.stars) / lawyer.rating_count
    db.session.commit()
    flash("Rating submitted.", "success")
    return redirect(url_for("my_bookings"))


def _run_db_migrations():
    """Apply schema updates for existing databases (new columns)."""
    try:
        inspector = inspect(db.engine)
        users_cols = {c["name"] for c in inspector.get_columns("users")}
        lp_cols = {c["name"] for c in inspector.get_columns("lawyer_profiles")}
        if "address" not in users_cols:
            db.session.execute(db.text("ALTER TABLE users ADD COLUMN address VARCHAR(255)"))
        if "bar_council_id" not in lp_cols:
            db.session.execute(db.text("ALTER TABLE lawyer_profiles ADD COLUMN bar_council_id VARCHAR(120)"))
        if "office_address" not in lp_cols:
            db.session.execute(db.text("ALTER TABLE lawyer_profiles ADD COLUMN office_address VARCHAR(255)"))
        db.session.commit()
    except Exception:
        db.session.rollback()


def _seed_laws_if_empty():
    """Seed sample IPC laws if the laws table is empty."""
    if Law.query.count() > 0:
        return
    sample_laws = [
        ("302", "murder, homicide, killing", "Whoever commits murder shall be punished with death or imprisonment for life."),
        ("304", "culpable homicide, negligence", "Whoever commits culpable homicide not amounting to murder shall be punished with imprisonment."),
        ("307", "attempt to murder", "Whoever does any act with such intention or knowledge that if he caused death he would be guilty of murder shall be punished."),
        ("420", "cheating, fraud", "Whoever cheats and thereby dishonestly induces the person deceived to deliver any property shall be punished."),
        ("375", "rape, sexual assault", "A man is said to commit rape who has sexual intercourse with a woman against her will or without her consent."),
        ("378", "theft", "Whoever, intending to take dishonestly any movable property out of the possession of any person without that person's consent, moves that property, is said to commit theft."),
        ("379", "theft, punishment", "Whoever commits theft shall be punished with imprisonment or with fine or with both."),
        ("406", "criminal breach of trust", "Whoever commits criminal breach of trust shall be punished with imprisonment."),
        ("498A", "cruelty, dowry, husband", "Whoever, being the husband or relative of the husband of a woman, subjects such woman to cruelty shall be punished."),
        ("323", "voluntary hurt, assault", "Whoever voluntarily causes hurt shall be punished with imprisonment or with fine or with both."),
        ("341", "wrongful restraint", "Whoever wrongfully restrains any person shall be punished with simple imprisonment or with fine or with both."),
        ("499", "defamation", "Whoever by words either spoken or intended to be read makes or publishes any imputation concerning any person intending to harm the reputation of such person, is said to defame that person."),
    ]
    for section_number, keywords, description in sample_laws:
        db.session.add(Law(section_number=section_number, keywords=keywords, description=description))
    db.session.commit()
    print(" * Seeded sample laws (IPC).")


def _seed_demo_lawyer_if_empty():
    """Seed one approved demo lawyer if none exist."""
    if LawyerProfile.query.filter_by(verified_status="approved").count() > 0:
        return
    demo_email = "demo.lawyer@example.com"
    u = User.query.filter_by(email=demo_email).first()
    if not u:
        u = User(name="Demo Lawyer", email=demo_email, phone="0000000000", role="lawyer")
        u.set_password("demo123")
        db.session.add(u)
        db.session.commit()
    lp = LawyerProfile.query.filter_by(user_id=u.id).first()
    if not lp:
        lp = LawyerProfile(
            user_id=u.id,
            specialization="Civil",
            experience_years=5,
            verified_status="approved",
            bio="Experienced civil lawyer for the Lawyers Consulting Portal.",
        )
        db.session.add(lp)
        db.session.commit()
    print(" * Seeded demo approved lawyer.")


@app.cli.command("init-db")
def init_db_command():
    """Initialize database tables and run migrations."""
    db.create_all()
    _run_db_migrations()
    _seed_laws_if_empty()
    _seed_demo_lawyer_if_empty()
    print("Database initialized and seeded.")


if __name__ == "__main__":
    with app.app_context():
        db.create_all()
        _run_db_migrations()
        _seed_laws_if_empty()
        _seed_demo_lawyer_if_empty()
    app.run(host="0.0.0.0", port=5000, debug=True)

