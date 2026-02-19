from flask import Flask, render_template, request, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin
from flask_migrate import Migrate
from flask.cli import with_appcontext


app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///tournaments.db'
app.config['SECRET_KEY'] = 'supersecret123'

db = SQLAlchemy(app)
migrate = Migrate(app, db)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"

class Tournament(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(20), nullable=False)

class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(20), nullable=False)
    access_code = db.Column(db.String(50), nullable=True)

with app.app_context():
    db.create_all()

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        username = request.form["username"]
        email = request.form["email"]
        password = generate_password_hash(request.form["password"])
        role = request.form["role"]

        # якщо роль потребує спец доступ
        if role in ["Admin", "Jury", "Organizer"]:
            access_code = request.form.get("access_code")
            # список дозволених кодів (можна зберігати в окремій таблиці)
            allowed_codes = ["ADMIN2026", "JURY2026", "ORG2026"]
            if access_code not in allowed_codes:
                return "У вас немає доступу для цієї ролі", 403
        else:
            access_code = None

        new_user = User(username=username, email=email,
                        password=password, role=role,
                        access_code=access_code)
        db.session.add(new_user)
        db.session.commit()

        return redirect(url_for("login"))
    return render_template("signup.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]
        user = User.query.filter_by(email=email).first()

        if user and check_password_hash(user.password, password):
            login_user(user)
            return redirect(url_for("dashboard"))
        else:
            return "Невірний логін або пароль"
    return render_template("login.html")

@app.route("/")
@app.route("/index")
def index():
    active_tournaments = Tournament.query.filter_by(status="Registration").all()
    running_tournaments = Tournament.query.filter_by(status="Running").all()
    finished_tournaments = Tournament.query.filter_by(status="Finished").all()

    team_submissions = None
    if current_user.is_authenticated and current_user.role == "Team":
        team_submissions = Submission.query.filter_by(team_id=current_user.id).all()

    return render_template("index.html",
                           active_tournaments=active_tournaments,
                           running_tournaments=running_tournaments,
                           finished_tournaments=finished_tournaments,
                           team_submissions=team_submissions)

@app.route("/create", methods=["GET", "POST"])
@login_required
def create():
    # доступ тільки для Admin
    if current_user.role != "Admin":
        return "У вас немає прав для створення турніру", 403

    if request.method == "POST":
        name = request.form["name"]
        description = request.form["description"]
        start_date = request.form.get("start_date")
        reg_start = request.form.get("reg_start")
        reg_end = request.form.get("reg_end")
        max_teams = request.form.get("max_teams")
        rounds = request.form.get("rounds", 1)
        status = request.form.get("status", "Draft")

        new_tournament = Tournament(
            name=name,
            description=description,
            status=status
        )
        db.session.add(new_tournament)
        db.session.commit()

        return redirect(url_for("tournaments"))

    return render_template("tournament.html")

@app.route("/register_team", methods=["GET", "POST"])
def register_team():
    if request.method == "POST":
        team_name = request.form["team_name"]
        members = request.form["members"]



        return redirect(url_for("home"))
    return render_template("register_team.html")


@app.route("/Tournaments")
def Tournaments():
    tournaments = Tournament.query.all()
    return render_template("Tournaments.html", tournaments=tournaments)


@app.route('/Profile')
def Profile():
    return render_template('Profile.html')

@app.route('/Leaderboard')
def Leaderboard():
    return render_template('Leaderboard.html')


@app.route("/dashboard")
@login_required
def dashboard():
    tournaments = Tournament.query.all()
    if current_user.role == "Admin":
        return render_template("admin_dashboard.html", tournaments=tournaments)
    elif current_user.role == "Team":
        return render_template("team_dashboard.html", tournaments=tournaments)
    elif current_user.role == "Jury":
        return render_template("jury_dashboard.html", tournaments=tournaments)
    elif current_user.role == "Organizer":
        return render_template("organizer_dashboard.html", tournaments=tournaments)
    else:
        return "Невідома роль"



if __name__ == '__main__':
    app.run(debug=True)
