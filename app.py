# app.py
from flask import Flask, jsonify, render_template, request, redirect, url_for, flash, session,send_from_directory,send_file
from models import SkillAssessment, db, User, Stats, Job ,Application,Employee
from werkzeug.utils import secure_filename
import os
from functools import wraps
import json
from datetime import date
import time
from flask_mailman import Mail, EmailMessage
import random
from dotenv import load_dotenv

app = Flask(__name__)
app.secret_key = "supersecretkey"

# Database setup
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///jobconnect.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["UPLOAD_FOLDER"]="static/uploads"
db.init_app(app)
UPLOAD_FOLDER = 'static/uploads/resumes'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
load_dotenv() 
app.config['MAIL_SERVER'] = os.getenv("MAIL_SERVER")
app.config['MAIL_PORT'] = int(os.getenv("MAIL_PORT"))
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = 'anushasacharya2005@gmail.com'
app.config['MAIL_PASSWORD'] = 'jzaw vsmr dfor ptci'



mail = Mail(app)
otp_storage={} 

def send_otp(email, otp):
    try:
        msg = EmailMessage(
            subject="Your OTP Code",
            body=f"Your OTP is: {otp}",
            from_email=app.config['MAIL_USERNAME'],
            to=[email]
        )
        msg.send()
        print(f"✅ OTP sent to {email}: {otp}")
        return True
    except Exception as e:
        print("❌ Error sending OTP:", e)
        return False

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in first.", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated_function


# Make sure tables exist. Must run after Product model is defined.
with app.app_context():
    db.create_all()
    u = User.query.filter_by(email="admin@gmail.com").first()
    if u:
        print("Found:", u.email, "hash:", bool(getattr(u, "password_hash", None)))
    else:
        print("User not found")
    # Initialize stats if not present
    if Stats.query.first() is None:
        stats = Stats(active_jobs=0, companies=0, job_seekers=0, successful_hires=0)
        db.session.add(stats)
        db.session.commit()

    # Create default admin if not exists
    if not User.query.filter_by(email="admin@gmail.com").first():
        u = User(name="Admin", email="admin@gmail.com", role="admin")
        u.set_password("admin123")
        db.session.add(u); db.session.commit()
        print("Admin created")
    else:
        print("Admin exists")

# -------------------- Routes --------------------

@app.route("/")
def home():
    stats = Stats.query.first()
    # If stats missing, provide defaults
    if stats is None:
        stats = Stats(active_jobs=0, companies=0, job_seekers=0, successful_hires=0)
    return render_template(
        "home.html",
        active_jobs=stats.active_jobs,
        companies=stats.companies,
        job_seekers=stats.job_seekers,
        successful_hires=stats.successful_hires
    )


# ...existing code...
@app.route("/admin/dashboard")
def admin_dashboard():
    employees = Employee.query.all()
    return render_template('admin_dashboard.html', employees=employees)
    # Check if user is logged in and is admin
    if "user_id" not in session or session.get("role") != "admin":
        flash("Access denied! Admins only.", "danger")
        return redirect(url_for("home"))

    # Fetch all jobs
    jobs = Job.query.order_by(Job.id.desc()).all()
    return render_template("admin_dashboard.html", jobs=jobs)

# ...existing code...



@app.route("/admin/add_job", methods=["GET", "POST"])
def add_job():
    
    if "user_id" not in session or session.get("role") != "admin":
        flash("Access denied! Admins only.", "danger")
        return redirect(url_for("login"))

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        company = request.form.get("company", "").strip()
        location = request.form.get("location", "").strip()
        job_type=request.form.get("job_type", "").strip()
        salary = request.form.get("salary", "").strip()
        skills=request.form.get("skills", "").strip()
        tags = request.form.get("tags", "").strip()
        description = request.form.get("description", "").strip()
        logo = request.files.get("logo")
        logo_filename = None
        if logo and logo.filename:
            os.makedirs(os.path.join(app.root_path, app.config["UPLOAD_FOLDER"]), exist_ok=True)
            logo_filename = secure_filename(logo.filename)
            save_path = os.path.join(app.root_path, app.config["UPLOAD_FOLDER"], logo_filename)
            logo.save(save_path)

        if not title or not company:
            flash("Title and Company are required.", "warning")
            return redirect(url_for("add_job"))

        job = Job(
            title=title,
            company=company,
            location=location,
            job_type=job_type,
            salary=salary,
            skills=skills,
            description=description,
            logo_filename=logo_filename)
        db.session.add(job)
        db.session.commit()
        flash("✅ Job added successfully!", "success")
        return redirect(url_for("admin_dashboard"))

    return render_template("add_job.html")


# Serve uploaded logos (Flask will serve from static/ but explicit route is optional)
@app.route("/uploads/<filename>")
def uploaded_file(filename):
    return send_from_directory(os.path.join(app.root_path, app.config["UPLOAD_FOLDER"]), filename)


# ...existing code...
@app.route("/admin/edit_job/<int:job_id>", methods=["GET", "POST"])
def edit_job(job_id):
    # admin-only
    if "user_id" not in session or session.get("role") != "admin":
        flash("Access denied! Admins only.", "danger")
        return redirect(url_for("login"))

    job = Job.query.get_or_404(job_id)

    if request.method == "POST":
        # read fields from form
        job.title = request.form.get("title", job.title).strip()
        job.company = request.form.get("company", job.company).strip()
        job.location = request.form.get("location", job.location).strip()
        job.job_type = request.form.get("job_type", job.job_type).strip()
        job.salary = request.form.get("salary", job.salary).strip()
        job.skills = request.form.get("skills", job.skills).strip()
        job.tags = request.form.get("tags", job.tags).strip()
        job.description = request.form.get("description", job.description).strip()

        # handle logo replacement
        logo = request.files.get("logo")
        if logo and logo.filename:
            os.makedirs(os.path.join(app.root_path, app.config["UPLOAD_FOLDER"]), exist_ok=True)
            new_filename = secure_filename(logo.filename)
            save_path = os.path.join(app.root_path, app.config["UPLOAD_FOLDER"], new_filename)
            logo.save(save_path)

            # remove old file if present and different
            if job.logo_filename and job.logo_filename != new_filename:
                try:
                    old_path = os.path.join(app.root_path, app.config["UPLOAD_FOLDER"], job.logo_filename)
                    if os.path.exists(old_path):
                        os.remove(old_path)
                except Exception:
                    pass

            job.logo_filename = new_filename

        # basic validation
        if not job.title or not job.company:
            flash("Title and Company are required.", "warning")
            return redirect(url_for("edit_job", job_id=job.id))

        db.session.commit()
        flash("✅ Job updated successfully!", "success")
        return redirect(url_for("admin_dashboard"))

    # GET -> render edit form
    return render_template("edit_job.html", job=job)
# ...existing code...

# ...existing code...
@app.route("/admin/delete_job/<int:job_id>", methods=["POST"])
def delete_job(job_id):
    # admin-only
    if "user_id" not in session or session.get("role") != "admin":
        flash("Access denied! Admins only.", "danger")
        return redirect(url_for("login"))

    job = Job.query.get_or_404(job_id)

    # remove stored logo file if present
    if job.logo_filename:
        try:
            file_path = os.path.join(app.root_path, app.config["UPLOAD_FOLDER"], job.logo_filename)
            if os.path.exists(file_path):
                os.remove(file_path)
        except Exception:
            pass

    db.session.delete(job)
    db.session.commit()
    flash("✅ Job deleted.", "success")
    return redirect(url_for("admin_dashboard"))
# ...existing code...

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email")
        otp = request.form.get("otp")

        user = User.query.filter_by(email=email).first()
        if not user:
            flash("Email not registered!", "danger")
            return redirect(url_for("login"))

        # ✅ Verify OTP
        if otp_storage.get(email) == otp:
            session["user_id"] = user.id
            session["email"] = user.email
            flash("✅ Login successful!", "success")
            return redirect(url_for("home"))
        else:
            flash("❌ Invalid OTP. Please try again.", "danger")
            return redirect(url_for("login"))

    return render_template("login.html")

    

# ...existing code...

@app.route("/verify-otp", methods=["GET", "POST"])
def verify_otp():
    if request.method == "POST":
        email = request.form.get("email")
        otp = request.form.get("otp")
        if otp_storage.get(email) == otp:
            user = User.query.filter_by(email=email).first()
            session['user_id'] = user.id
            session['role'] = user.role
            otp_storage.pop(email)
            flash("Login successful!", "success")
            return redirect(url_for("home"))
        else:
            flash("Invalid OTP", "danger")
            return redirect(url_for("login"))
    email = session.get('otp_email', '')
    return render_template("verify_otp.html", email=email)



@app.route("/send-otp")
def send_otp():
    email = request.args.get("email")
    if not email:
        return jsonify({"success": False, "error": "Email missing"})

    otp = str(random.randint(100000, 999999))
    otp_storage[email] = otp
    session['otp_email'] = email

    try:
        msg = EmailMessage(
            subject="Your OTP Code",
            body=f"Your OTP is: {otp}",
            from_email=app.config['MAIL_USERNAME'],
            to=[email]
        )
        msg.send()
        print(f"✅ OTP sent to {email}: {otp}")
        return jsonify({"success": True})
    except Exception as e:
        print("❌ Email send error:", e)
        return jsonify({"success": False, "error": str(e)})



@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        first_name = request.form.get("first_name", "").strip()
        last_name = request.form.get("last_name", "").strip()
        email = request.form.get("email", "").strip()
        phone = request.form.get("phone", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")
        role = request.form.get("role", "user").strip()  # default to user

        if password != confirm_password:
            flash("Passwords do not match.", "danger")
            return redirect(url_for("signup"))

        if User.query.filter_by(email=email).first():
            flash("Email already registered.", "warning")
            return redirect(url_for("signup"))

        new_user = User(name=f"{first_name} {last_name}".strip(), email=email, role=role or "user")
        new_user.set_password(password)

        db.session.add(new_user)
        db.session.commit()
        flash("Signup successful. Please login.", "success")
        return redirect(url_for("login"))

    return render_template("signup.html")

# ...existing code...
@app.route("/jobs")
def jobs():
    title = request.args.get("title", "").strip().lower()
    location = request.args.get("location", "").strip().lower()
    category = request.args.get("category", "").strip().lower()

    # Start with all jobs
    jobs_query = Job.query

    # Filter by title keyword
    if title:
        jobs_query = jobs_query.filter(Job.title.ilike(f"%{title}%"))

    # Filter by location
    if location:
        jobs_query = jobs_query.filter(Job.location.ilike(f"%{location}%"))


    jobs = jobs_query.all()

    return render_template("jobs.html", jobs=jobs)

# ...existing code...

@app.route('/apply_job/<int:job_id>', methods=['GET', 'POST'])
def apply_job(job_id):
    if not session.get('user_id'):
        return redirect(url_for('login'))

    user = User.query.get(session['user_id'])
    job = Job.query.get_or_404(job_id)

    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        resume_file = request.files.get('resume')
        resume_filename = None
        profile_pic = request.files.get('profile_pic')
        if profile_pic and profile_pic.filename != '':
            filename = secure_filename(profile_pic.filename)
            profile_pic.save(os.path.join('static/uploads/', filename))
            user.profile_pic = f'static/uploads/{filename}'

        # Save resume if uploaded
        if resume_file and resume_file.filename != '':
            filename = secure_filename(resume_file.filename)
            # Ensure the uploads folder exists
            os.makedirs(UPLOAD_FOLDER, exist_ok=True)
            file_path = os.path.join(UPLOAD_FOLDER, filename)
            resume_file.save(file_path)
            resume_filename = filename

        # Check if the user has already applied for this job
        existing_application = Application.query.filter_by(user_id=user.id, job_id=job.id).first()
        if existing_application:
            flash('You have already applied for this job!', 'warning')
            return redirect(url_for('jobs'))

        # Create new application
        application = Application(
            user_id=user.id,
            job_id=job.id,
            name=name,
            email=email,
            resume_filename=resume_filename,
            status='Applied'
        )
        db.session.add(application)
        db.session.commit()

        flash('Your application has been submitted successfully!', 'success')
        return redirect(url_for('profile'))  # Redirect to profile page

    return render_template('apply_job.html', job=job)

@app.route("/admin")
def admin_root():
    # redirect to dashboard for admins
    if session.get("role") == "admin":
        return redirect(url_for("admin_dashboard"))
    flash("Access denied! You are not an admin.", "danger")
    return redirect(url_for("login"))

@app.route("/user")
def user_dashboard():
    if "user_id" in session and session.get("role") == "user":
        jobs = Job.query.order_by(Job.id.desc()).all()
        stats = Stats.query.first() or Stats(active_jobs=0, companies=0, job_seekers=0, successful_hires=0)
        return render_template("user_dashboard.html", jobs=jobs, stats=stats)
    
    flash("Access denied! You are not a user.", "danger")
    return redirect(url_for("home"))

@app.route('/join_employee', methods=['GET', 'POST'])
def join_employee():
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        phone = request.form.get('phone')
        skills = request.form.get('skills')
        experience = request.form.get('experience')
        position = request.form.get('position')
        
        profile_pic_file = request.files.get('profile_pic')
        resume_file = request.files.get('resume')

        profile_pic_filename = None
        resume_filename = None

        # Save profile picture
        if profile_pic_file and profile_pic_file.filename != '':
            profile_pic_filename = secure_filename(profile_pic_file.filename)
            profile_pic_file.save(os.path.join(app.config['UPLOAD_FOLDER'], profile_pic_filename))
        
        # Save resume
        if resume_file and resume_file.filename != '':
            resume_filename = secure_filename(resume_file.filename)
            resume_file.save(os.path.join(app.config['UPLOAD_FOLDER'], resume_filename))
        
        # Create user
        new_user = Employee(
            name=name,
            email=email,
            phone=phone,
            position=position,
            role='employee',
            experience=experience,
            skills=skills,  
            profile_pic=profile_pic_filename,
            resume_filename=resume_filename
        )
        db.session.add(new_user)
        db.session.commit()
        flash("Employee account created successfully!", "success")
        return redirect(url_for('home'))

    return render_template('join_employee.html')

@app.route("/check-session")
def check_session():
    return f"Session: {session}"


@app.route("/about")
def about():
    return render_template("about.html")


@app.route("/career-tools")
def career_tools():
    return render_template("career_tools.html")

@app.route("/companies")
def companies():
    companies_data = [
        {
            "name": "TechCorp Solutions",
            "industry": "Technology",
            "rating": 4.8,
            "location": "San Francisco, CA",
            "employees": "2,500",
            "founded": "2015",
            "open_jobs": 47,
            "description": "Leading technology company building innovative solutions for the future of work and productivity.",
            "logo": "https://cdn-icons-png.flaticon.com/512/2965/2965875.png"
        },
        {
            "name": "DeepMind Labs",
            "industry": "Artificial Intelligence",
            "rating": 4.9,
            "location": "London, UK",
            "employees": "800",
            "founded": "2010",
            "open_jobs": 23,
            "description": "Pioneering AI research company focused on developing advanced artificial intelligence systems.",
            "logo": "https://cdn-icons-png.flaticon.com/512/2103/2103665.png"
        },
        {
            "name": "Creative Studios",
            "industry": "Design & Creative",
            "rating": 4.6,
            "location": "New York, NY",
            "employees": "150",
            "founded": "2018",
            "open_jobs": 15,
            "description": "Award-winning creative agency specializing in digital experiences and brand design.",
            "logo": "https://cdn-icons-png.flaticon.com/512/3135/3135715.png"
        },
        {
        "name": "HealthPlus Inc.",
        "industry": "Healthcare",
        "rating": 4.5,
        "location": "Boston, MA",
        "employees": "1,200",
        "founded": "2010",
        "open_jobs": 30,
        "description": "Healthcare company focused on developing smart medical devices and digital health solutions.",
        "logo": "https://cdn-icons-png.flaticon.com/512/2965/2965861.png"
    },
    {
        "name": "EcoEnergy Corp.",
        "industry": "Renewable Energy",
        "rating": 4.7,
        "location": "Austin, TX",
        "employees": "800",
        "founded": "2012",
        "open_jobs": 15,
        "description": "Innovative renewable energy solutions provider, helping businesses transition to sustainable energy.",
        "logo": "https://cdn-icons-png.flaticon.com/512/2965/2965857.png"
    },
    {
        "name": "FinTech Global",
        "industry": "Financial Technology",
        "rating": 4.6,
        "location": "New York, NY",
        "employees": "1,500",
        "founded": "2016",
        "open_jobs": 40,
        "description": "Developing cutting-edge financial software and digital banking solutions for modern businesses.",
        "logo": "https://cdn-icons-png.flaticon.com/512/2965/2965870.png"
    },
    {
        "name": "AutoDrive AI",
        "industry": "Automotive Technology",
        "rating": 4.4,
        "location": "Detroit, MI",
        "employees": "3,000",
        "founded": "2014",
        "open_jobs": 25,
        "description": "Leading autonomous vehicle company creating AI-powered solutions for safer roads.",
        "logo": "https://cdn-icons-png.flaticon.com/512/2965/2965848.png"
    },
    {
    "name": "CloudNet Solutions",
    "industry": "Cloud Computing",
    "rating": 4.9,
    "location": "Seattle, WA",
    "employees": "1,800",
    "founded": "2013",
    "open_jobs": 35,
    "description": "Pioneering cloud infrastructure and services provider, helping businesses scale securely and efficiently.",
    "logo": "https://cdn-icons-png.flaticon.com/512/2965/2965881.png"
}

    ]
    return render_template("companies.html", companies=companies_data)

@app.route("/post_job", methods=["GET", "POST"])
def post_job():
    if request.method == "POST":
        title = request.form.get("title")
        company= request.form.get("company")
        location = request.form.get("location")
        job_type = request.form.get("job_type")
        salary = request.form.get("salary")
        skills = request.form.get("skills")
        description = request.form.get("description")
        
        # Handle file upload
        logo_file = request.files.get("logo")
        logo_filename = None
        if logo_file and logo_file.filename != "":
            logo_filename = secure_filename(logo_file.filename)
            logo_file.save(os.path.join(app.config['UPLOAD_FOLDER'], logo_filename))
        
        # Save to database
        new_job = Job(
            title=title,
            company=company,
            location=location,
            job_type=job_type,
            salary=salary,
            skills=skills,
            description=description,
            logo_filename=logo_filename
        )
        db.session.add(new_job)
        db.session.commit()
        flash("Job posted successfully!", "success")
        return redirect(url_for("jobs"))
    
    return render_template("post_job.html")


@app.route("/profile", methods=["GET", "POST"])
def profile():
    if "user_id" not in session:
        flash("Please log in first", "warning")
        return redirect(url_for("login"))

    user = User.query.get(session["user_id"])
    if not user:
        flash("User not found", "danger")
        return redirect(url_for("login"))

    if request.method == "POST":
        # Update user fields (not stored in DB permanently, just for session)
        user.name = request.form.get("name") or user.name
        user.email = request.form.get("email") or user.email
        user.phone = request.form.get("phone") or user.phone
        user.bio = request.form.get("bio") or user.bio
        user.skills = request.form.get("skills") or user.skills

        # Handle profile picture upload
        file = request.files.get("profile_pic")
        if file and file.filename:
            filename = secure_filename(file.filename)
            filename = f"{int(time.time())}_{filename}"
            file.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))
            user.profile_pic = filename

        db.session.commit()
        flash("✅ Profile updated successfully!", "success")
        return redirect(url_for("profile"))

    # 🟢 Fetch applied and posted jobs after all updates
    applied_jobs = Application.query.filter_by(user_id=user.id).all()
    posted_jobs = []
    if user.role == "employer":  # or "admin" depending on your logic
        posted_jobs = Job.query.filter_by(applied_jobs=user.id).all()

    # Render template with all data
    return render_template("profile.html", user=user, applied_jobs=applied_jobs, posted_jobs=posted_jobs)



@app.route('/profile/dashboard')
def profile_dashboard():
    if not session.get('user_id'):
        return redirect(url_for('login'))
    user = User.query.get(session['user_id'])
    applied_jobs = Application.query.filter_by(user_id=user.id).all()
    return render_template('profile_dashboard.html', user=user)

@app.route('/profile/posted')
def profile_posted_jobs():
    if not session.get('user_id'):
        return redirect(url_for('login'))
    user = User.query.get(session['user_id'])
    posted_jobs = Job.query.filter_by(company_id=user.id).all() if user.role == 'employer' else []
    return render_template('profile_posted_jobs.html', user=user, posted_jobs=posted_jobs)

@app.route('/profile/settings')
def profile_settings():
    if not session.get('user_id'):
        return redirect(url_for('login'))
    user = User.query.get(session['user_id'])
    return render_template('profile_settings.html', user=user)

@app.route('/update_profile', methods=['POST'])
def update_profile():
    if not session.get('user_id'):
        return redirect(url_for('login'))

    user = User.query.get(session['user_id'])

    # Update text fields
    user.name = request.form.get('name')
    user.email = request.form.get('email')
    user.phone = request.form.get('phone')
    user.bio = request.form.get('bio')
    
    # Update skills (comma-separated)
    skills = request.form.get('skills', '')
    user.skills = skills.strip()
    
    # Update education (each line as a dict)
    education_text = request.form.get('education', '')
    education_list = []
    for line in education_text.strip().split('\n'):
        parts = line.split('|')  # Use pipe | to separate degree|institution|year
        if len(parts) == 3:
            education_list.append({
                "degree": parts[0].strip(),
                "institution": parts[1].strip(),
                "year": parts[2].strip()
            })
    user.education = education_list

    # Update experience (each line as a dict)
    experience_text = request.form.get('experience', '')
    experience_list = []
    for line in experience_text.strip().split('\n'):
        parts = line.split('|')  # title|company|years|description
        if len(parts) == 4:
            experience_list.append({
                "title": parts[0].strip(),
                "company": parts[1].strip(),
                "years": parts[2].strip(),
                "description": parts[3].strip()
            })
    user.experience = experience_list

    # Update profile picture
    if 'profile_pic' in request.files:
        pic = request.files['profile_pic']
        if pic.filename != '':
            filename = secure_filename(pic.filename)
            pic.save(os.path.join('static/uploads', filename))
            user.profile_pic = url_for('static', filename='uploads/' + filename)

    # Commit changes
    db.session.commit()
    flash('Profile updated successfully!', 'success')
    return redirect(url_for('profile_dashboard'))


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("home"))

@app.route('/career-tools/resume-builder', methods=['GET', 'POST'])
def resume_builder():
    if request.method == 'POST':
        # Collect form data
        name = request.form.get('name')
        email = request.form.get('email')
        phone = request.form.get('phone')
        skills = request.form.get('skills')
        education = request.form.get('education')
        experience = request.form.get('experience')
        summary = request.form.get('summary')

        # Render resume in browser
        return render_template('resume_preview.html',
                               name=name,
                               email=email,
                               phone=phone,
                               skills=skills,
                               education=education,
                               experience=experience,
                               summary=summary)

    return render_template('resume_builder.html')
    return redirect(url_for('career_tools'))


@app.route('/skill-assess', methods=['GET', 'POST'])
def skill_assess():
    questions = [
        {"q": "Python is a statically typed language?", "options": ["True", "False"], "answer": "False"},
        {"q": "HTML stands for Hyper Text Markup Language?", "options": ["True", "False"], "answer": "True"},
        {"q": "Flask is a Python web framework?", "options": ["True", "False"], "answer": "True"},
        {"q": "CSS is used for database management?", "options": ["True", "False"], "answer": "False"},
        {"q": "SQL is a programming language?", "options": ["True", "False"], "answer": "False"},
        {"q": "JavaScript is used for web development?", "options": ["True", "False"], "answer": "True"},
        {"q": "Git is a version control system?", "options": ["True", "False"], "answer": "True"},
        {"q": "HTTP stands for HyperText Transfer Protocol?", "options": ["True", "False"], "answer": "True"},
        {"q": "Bootstrap is a Python library?", "options": ["True", "False"], "answer": "False"},
        {"q": "JSON is used for data interchange?", "options": ["True", "False"], "answer": "True"}
    ]

    if request.method == "POST":
        # Collect answers
        score = 0
        total = len(questions)
        for i, q in enumerate(questions):
            ans = request.form.get(f"q{i}")
            if ans == q["answer"]:
                score += 1
        
        # Pass data to certificate
        user_name = request.form.get("name") or "Anonymous"
        today = date.today().strftime("%d %B %Y")
        return render_template("certificate.html", name=user_name, score=score, total=total, date=today)

    return render_template("skill_assess.html", questions=questions,enumerate=enumerate)
    return redirect(url_for('career_tools'))

@app.route('/career-tools/career-path-planner')
def career_path_planner():
    user = None
    if session.get('user_id'):
        user = User.query.get(session['user_id'])

    # Example career milestones
    career_path = [
        {
            "milestone": "Learn Digital Marketing Basics",
            "duration": "1 month",
            "required_skills": ["SEO", "SEM", "Social Media", "Email Marketing"],
            "status": "completed"
        },
        {
            "milestone": "Create Marketing Projects",
            "duration": "2 months",
            "required_skills": ["Content Creation", "Google Analytics", "Campaign Management"],
            "status": "in-progress"
        },
        {
            "milestone": "Apply for Internship",
            "duration": "1 month",
            "required_skills": ["Resume Building", "Portfolio", "Interview Skills"],
            "status": "upcoming"
        },
        {
            "milestone": "Digital Marketing Specialist Role",
            "duration": "3 months",
            "required_skills": ["Advanced SEO", "Ad Campaign Optimization", "Reporting KPIs"],
            "status": "upcoming"
        }
    ]

    user_skills = []
    if request.method == 'POST':
        # Get skills input from user
        skills_input = request.form.get('skills')  # comma-separated
        if skills_input:
            user_skills = [s.strip() for s in skills_input.split(',')]


    # Add missing and recommended skills for each milestone
    for milestone in career_path:
        milestone_skills = milestone["required_skills"]
        milestone["missing_skills"] = [s for s in milestone_skills if s not in user_skills]
        milestone["recommended_skills"] = [s for s in milestone_skills if s not in user_skills][:3]  # top 3 recommendations

    return render_template("career_path_planner.html", career_path=career_path)
    return redirect(url_for('career_tools'))


@app.route('/career-tools/interview-prep')
def interview_prep():
    # Mock 5 jobs for interview preparation
    jobs = [
        {
            "title": "Digital Marketing Specialist",
            "company": "Tech Solutions Inc.",
            "questions": [
                "What is your experience with SEO campaigns?",
                "Explain a successful social media strategy you executed.",
                "How do you measure ROI on marketing campaigns?"
            ],
            "tips": [
                "Prepare your past project examples",
                "Understand key marketing metrics",
                "Research the company and industry trends"
            ],
            "resources": [
                "https://www.hubspot.com/resources",
                "https://moz.com/learn/seo",
                "https://www.coursera.org/learn/digital-marketing"
            ]
        },
        {
            "title": "Software Engineer",
            "company": "InnovateTech",
            "questions": [
                "Explain a complex project you worked on.",
                "What are your preferred programming languages?",
                "How do you handle debugging and testing?"
            ],
            "tips": [
                "Brush up on data structures & algorithms",
                "Practice coding questions online",
                "Prepare clear explanations of your projects"
            ],
            "resources": [
                "https://leetcode.com/",
                "https://www.geeksforgeeks.org/",
                "https://www.hackerrank.com/"
            ]
        },
        {
            "title": "Project Manager",
            "company": "GlobalCorp",
            "questions": [
                "Describe a project you successfully led.",
                "How do you handle tight deadlines?",
                "Explain your risk management process."
            ],
            "tips": [
                "Know project management methodologies",
                "Prepare examples of leadership and teamwork",
                "Review common PM frameworks (Agile, Scrum)"
            ],
            "resources": [
                "https://www.pmi.org/learning/library",
                "https://www.coursera.org/learn/project-management",
                "https://www.scrum.org/resources"
            ]
        },
        {
            "title": "Data Analyst",
            "company": "DataCorp",
            "questions": [
                "How do you clean and validate data?",
                "Explain a data visualization you created.",
                "How do you communicate findings to stakeholders?"
            ],
            "tips": [
                "Practice Excel, SQL, and Python skills",
                "Know visualization tools (Tableau, Power BI)",
                "Prepare examples of actionable insights"
            ],
            "resources": [
                "https://www.kaggle.com/learn",
                "https://www.datacamp.com/",
                "https://www.coursera.org/learn/data-analytics"
            ]
        },
        {
            "title": "HR Specialist",
            "company": "PeopleFirst Ltd.",
            "questions": [
                "Explain your experience with recruitment.",
                "How do you handle conflict resolution?",
                "Describe an HR policy you implemented."
            ],
            "tips": [
                "Review HR processes and labor laws",
                "Prepare examples of employee engagement",
                "Brush up on interview techniques"
            ],
            "resources": [
                "https://www.shrm.org/resourcesandtools",
                "https://www.coursera.org/learn/hr-management",
                "https://www.udemy.com/topic/hr/"
            ]
        }
    ]

    return render_template('interview_prep.html', jobs=jobs)


@app.route('/career-tools/career-resources')
def career_resources():
    resources = {
        "Industry Insights": [
            {"title": "TechCrunch - Technology News", "link": "https://techcrunch.com/"},
            {"title": "Harvard Business Review", "link": "https://hbr.org/"},
            {"title": "Forbes - Business Insights", "link": "https://www.forbes.com/business/"}
        ],
        "Skill Development Guides": [
            {"title": "Coursera - Online Courses", "link": "https://www.coursera.org/"},
            {"title": "Udemy - Skill Learning", "link": "https://www.udemy.com/"},
            {"title": "LinkedIn Learning", "link": "https://www.linkedin.com/learning/"}
        ],
        "Expert Career Tips": [
            {"title": "The Muse - Career Advice", "link": "https://www.themuse.com/advice"},
            {"title": "Glassdoor Blog", "link": "https://www.glassdoor.com/blog/"},
            {"title": "Indeed Career Guide", "link": "https://www.indeed.com/career-advice"}
        ]
    }
    return render_template('career_resources.html', resources=resources)

if __name__ == "__main__":
    # Keep debug=True while developing; remove or set to False in production.
    app.run(debug=True)
