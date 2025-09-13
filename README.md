# 🎯 Facial Attendance Backend

A Django-based backend system for facial recognition-based student attendance tracking. This system enables lecturers to create and manage attendance sessions while students are authenticated via facial recognition.

---

## 🚀 Features

- 📸 Facial recognition login and attendance
- 👨‍🏫 Lecturer session creation and management
- 🧑‍🎓 Student registration and attendance tracking
- 🔐 Token-based authentication for students and lecturers
- 📬 Email notifications on login and welcome events
- 🗓️ Timetable and class scheduling support
- 🌍 Geo-verification using location data
- 🛠️ Modular architecture across apps (student, lecturer, timetable, etc.)

---

## 🛠️ Tech Stack

- **Backend Framework:** Django, Django REST Framework  
- **Database:** SQLite3 (for local development)  
- **Facial Recognition:** `face_recognition` and `OpenCV` (assumed)  
- **Auth:** Token-based authentication  
- **Environment Management:** `venv`  
- **Emailing:** Django `EmailMessage`

---

## 📂 Project Structure

```
backend/
│
├── attendance/             # Attendance logic & penalties
├── authentication/         # Face training, verification & auth endpoints
├── student/                # Student registration, geo utils, email utils
├── lecturer/               # Lecturer model, views, forms
├── timetable/              # Timetabling functionality
├── facial_attendance/      # Django project settings and WSGI/ASGI
├── templates/emails/       # Email templates (HTML and plain text)
├── manage.py
├── dedupe_embeddings.py
├── requirement.txt
├── db.sqlite3              # Dev database (ignored in Git)
├── .env                    # Environment secrets (ignored in Git)
└── .gitignore
```

---

## ⚙️ Setup Instructions

### 1. Clone the Repo
```bash
git clone https://github.com/Chasemako0/Facial-attendance-backend.git
cd Facial-attendance-backend
```

### 2. Create a Virtual Environment
```bash
python -m venv .venv
# Activate the environment
source .venv/bin/activate       # macOS/Linux
.venv\Scripts\activate          # Windows
```

### 3. Install Dependencies
```bash
pip install -r requirement.txt
```

### 4. Apply Migrations
```bash
python manage.py migrate
```

### 5. Run the Development Server
```bash
python manage.py runserver
```

---

## 🔐 Environment Setup

Create a `.env` file in the root directory and include your sensitive config:

```env
SECRET_KEY=your_django_secret_key
EMAIL_HOST_USER=your_email@example.com
EMAIL_HOST_PASSWORD=your_email_password
```

---

## 📦 .gitignore (Already Set Up)

These are already being ignored:
```
.venv/
env/
.idea/
db.sqlite3
.env
__pycache__/
*.pyc
media/
*.log
```

To force remove them from Git if already added:
```bash
git rm -r --cached .env db.sqlite3 .venv env
git commit -m "Cleaned up ignored files"
git push
```

---

## ✅ To-Do (Planned Enhancements)

- [ ] Docker support for easier deployment
- [ ] Admin dashboard with analytics
- [ ] API docs using Swagger/OpenAPI
- [ ] Unit + integration test coverage

---

## 🤝 Contributing

Want to make this better? Fork it, make changes, and submit a PR.

---

## 📬 Contact

Built by [@Chasemako0](https://github.com/Chasemako0)  
Email: **makochased@gmail.com**
