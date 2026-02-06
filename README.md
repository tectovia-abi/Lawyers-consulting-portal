# ⚖️ Lawyers Consulting Portal (ConsultLaw)

ConsultLaw is a premium, mission-driven legal technology platform dedicated to **democratizing legal support**. By bridging the gap between complex legal systems and everyday citizens, we empower users with transparency, technology, and trust.

Whether you are a citizen seeking justice or a legal professional looking to expand your digital reach, ConsultLaw provides a unified ecosystem for legal research, verified connections, and seamless consultation management.

## 🚀 Features

- **User Dashboard:** Track booking statuses, manage consultations, and rate your experience.
- **Lawyer Portal:** Manage incoming case requests, update case progress, and build a professional profile.
- **Admin Panel:** Verify lawyer profiles, manage users, and oversee platform activity.
- **Law Library:** Searchable database of legal sections (IPC) with keywords and detailed descriptions.
- **Interactive Ratings:** Built-in feedback loop for transparency and trust.
- **Modern UI:** Responsive, premium design powered by Bulma CSS.

## 🛠️ Tech Stack

- **Backend:** Flask 3.0.0
- **Database:** SQLAlchemy (SQLite/MySQL support)
- **Frontend:** Bulma CSS, Font Awesome, Google Fonts (Inter)
- **Environment:** Python-dotenv

## ⚙️ Setup & Installation

### 1. Prerequisites
- Python 3.8 or higher installed on your system.

### 2. Clone & Navigate
```bash
# Navigate to the project directory
cd "Lawyers consulting portal"
```

### 3. Virtual Environment (Recommended)
```bash
# Create a virtual environment
python -m venv venv

# Activate it (Windows)
venv\Scripts\activate
```

### 4. Install Dependencies
```bash
pip install -r requirements.txt
```

### 5. Configuration (.env)
Create a `.env` file in the root directory and add the following configuration:

```env
# --- Database Configuration ---
# Leave DB_HOST empty to use the local SQLite (app.db)
DB_HOST=localhost
DB_PORT=3306
DB_NAME=law_portal
DB_USER=root
DB_PASS=your_password  # Update with your MySQL password

# --- Flask Security ---
SECRET_KEY=y0ur-5tr0ng-53cr3t-k3y-h3r3
```

### 6. Initialize Database
The application automatically creates tables and seeds demo data on the first run. You can also manually initialize it using:
```bash
flask init-db
```

### 7. Run the Application
```bash
python app.py
```
Visit the portal at: `http://127.0.0.1:5000/`

---

## 🔄 User Workflows

### 🛡️ For Citizens
1. **Register/Login** to your account.
2. **Find a Lawyer** using filters for specialization or ratings.
3. **Book a Consultation** by providing case details.
4. **Track Status** and **Rate Highly** once the case is resolved.

### ⚖️ For Lawyers
1. **Register** as a Lawyer and complete your professional profile.
2. **Wait for Verification** (Admin approval is required for visibility).
3. **Manage Requests** from your dashboard (Accept/Reject).
4. **Update Cases** and mark them as "Completed" to finalize the workflow.

---

## 📂 Project Structure
- `app.py`: Core application logic, models, and routes.
- `templates/`: Jinja2 templates for all UI components.
- `requirements.txt`: Python package dependencies.
- `.env`: Environment variables (Securely store credentials).
- `app.db`: SQLite database file.

---
*© 2026 ConsultLaw. Built for excellence in legal consulting.*
