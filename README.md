# ReTech PRO: Repair Inventory Management System - professional web application

> **[🇷🇺 Читать на русском языке](README.RU.md)**


The Repair Inventory Management System is a modern web application for automating service centers, workshops, and maintenance departments. The system allows you to track repair requests, manage your customer base, and inventory in real time.

A full-stack management system built on **FastAPI**, **React (CRA)**, and **PostgreSQL**. The project uses **uv** for lightning-fast Python dependency management and **Docker** for easy deployment.

## 🚀 Key Features

✅ **Full Task Management** - Create, read, update, and delete tasks
- 🎨 **Beautiful User Interface** - Professional design with a blue gradient theme (#3B82F6 → #1D4ED8)
- 🌓 **Dark/Light Theme** - Switch between themes with data saved to local storage
- 📊 **Analytics Dashboard** - Track performance with interactive charts
- 📧 **Email Notifications** - SMTP Integration for Task Events
- Instant Task Creation Notification
- Email Reminder 1 Minute After Creation
- Task Completion Notification
- Task Deletion Notification
- 🔐 **JWT Authentication** - Secure Login and Registration
- 📱 **Responsive Design** - Works great on mobile devices and computers
- 🎯 **Priority levels** - Organize tasks by low, medium, or high priority
- 🔍 **Advanced filters** - Search and filter by status and priority
- 📥 **Export to CSV** - Export data about your tasks
- ⚡ **Real-time updates** - Instant UI updates upon completion of operations

## 📸 Pages

1. **Dashboard** - Overview with cards and recent tasks
2. **All tasks** - Full task list with search and filters
3. **Analytics** - Performance trends and statistics with charts
4. **Settings** - Profile management, theme switching, and CSV export

## 🚀 Tech stack

### Backend
* **Framework:** [FastAPI](https://fastapi.tiangolo.com/) (Python 3.12)
* **Package Manager:** [uv](https://github.com/astral-sh/uv)
* **Database:** PostgreSQL 15
* **Security:** JWT (Jose), Passlib (Bcrypt)
* **Task Scheduling:** APScheduler (for notifications and background tasks)
* **Testing:** Pytest

### Frontend
* **Framework:** React (CRA)
* **Web Server:** Nginx (in a Docker container)

### Infrastructure
* **Containerization:** Docker, Docker Compose
* **CI/CD:** GitHub Actions / Healthchecks support

## 🛠 Project Architecture (backend)

The project is built on a modular principle:
* `app/api/routers/` — endpoints divided by areas of responsibility (Auth, Tasks).
* `app/core/` — the system core: security, configuration, and scheduler.
* `app/db/` — database connection logic and schema initialization.
* `app/schemas.py` — Pydantic models for data validation.

## 📂 Project Structure

```
├── repair-inventory-management-system/
│ └── README.md # Project Documentation (EN)
│ └── README.RU.md # Project Documentation (RU)
│ └── database.sql
│ └── docker-compose.yml
│ └── setup.bat
│ └── setup.sh
│ ├── .github/
│ │ ├── workflows/
│ │ │ └── ci.yml
│ ├── backend/
│ │ └── Dockerfile
│ │ └── pyproject.toml
│ │ └── pytest.ini
│ │ └── requirements.txt # List of Python dependencies
│ │ └── uv.lock
│ │ ├── app/
│ │ │ └── __init__.py
│ │ │ └── email_service.py
│ │ │ └── jwt.py
│ │ │ └── main.py # Application entry point
│ │ │ └── schemas.py
│ │ │ ├── api/
│ │ │ │ └── __init__.py
│ │ │ │ ├── routers/
│ │ │ │ │ └── __init__.py
│ │ │ │ │ └── auth.py
│ │ │ │ │ └── tasks.py
│ │ │ ├── core/
│ │ │ │ └── __init__.py
│ │ │ │ └── scheduler.py
│ │ │ │ └── security.py
│ │ │ ├── db/
│ │ │ │ └── __init__.py
│ │ │ │ └── database.py
│ │ │ ├── tests/
│ │ │ │ └── __init__.py
│ │ │ │ └──conftest.py
│ │ │ │ └── test_db.py
│ │ │ │ └── test_db_logic.py
│ │ │ │ └── test_integration.py
│ ├── frontend/
│ │ └── Dockerfile
│ │ └── package.json # Project configuration and dependencies
│ │ └── postcss.config.js
│ │ └── tailwind.config.js
│ │ ├── public/ # Static resources (html, icons)
│ │ │ └── favicon.ico
│ │ │ └── index.html
│ │ │ └── logo192.png
│ │ │ └── logo512.png
│ │ │ └── manifest.json
│ │ │ └── robots.txt
│ │ ├── src/ # Application source code
│ │ │ └── App.js
│ │ │ └── i18n.js
│ │ │ └── index.css
│ │ │ └── index.js
│ │ │ ├── components/ # UI components
│ │ │ │ └── AllTasks.js
│ │ │ │ └── Analytics.js
│ │ │ │ └── Dashboard.js
│ │ │ │ └── Login.js
│ │ │ │ └── Navbar.js
│ │ │ │ └── Settings.js
│ │ │ │ └── Sidebar.js
│ │ │ │ └── Signup.js
│ │ │ ├── locales/
│ │ │ │ ├── en/
│ │ │ │ │ └── translation.json
│ │ │ │ ├── ru/
│ │ │ │ │ └── translation.json
│ │ │ ├── services/
│ │ │ │ └── api.js
```

## 📦 Installation and Launch

### Method 1: Via Docker (Recommended)

Make sure you have [Docker](https://www.docker.com/) and [Docker Compose](https://docs.docker.com/compose/) installed.

1. Clone the repository.
2. In the project root, run:
```bash
docker compose up --build
```
3. The API will be available at: `http://localhost:8000`
4. Swagger documentation: `http://localhost:8000/docs`
5. Adminer (database management): `http://localhost:8080`

### Method 2: Local Development

1. Navigate to the backend folder:
```bash
cd backend
```
2. Create a virtual environment and install dependencies (using uv or pip):
```bash
uv sync
# or
pip install -r requirements.txt
```
3. Configure the `.env` file based on `.env.example`. DATABASE_URL=postgresql://username:password@localhost:5432/taskflow
SECRET_KEY=your-secret-key-here

# SMTP Configuration (for email notifications)

SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your-email@gmail.com

SMTP_PASSWORD=your-app-password
SMTP_FROM_EMAIL=your-email@gmail.com

```
## 📧 Mail Setup (Gmail SMTP)
For sending emails to work:

- Enable two-factor authentication in your Google account

- Go to Google Account > Security > Two-Step Verification > App Passwords

- Generate an app password and use it in `SMTP_PASSWORD`

4. Start the server:

```bash
uv run uvicorn app.main:app --reload
```

5. Frontend Configuration

cd frontend

npm install

npm start

The application will automatically use http://localhost:8000/api as the base URL.
------------------------------

## 🔐 Security

* All passwords are hashed using `bcrypt`.
* Authentication is implemented via Bearer tokens (JWT).
* CORS policies are implemented to protect against unauthorized requests.

## 🧪 Testing and CI/CD
Uses GitHub Actions to ensure code quality.

* Backend tests: Uses pytest and httpx.

cd backend

uv run pytest app/tests

* Frontend Build: Automatically checked on every push request to ensure there are no build errors.

## 🎯 Usage

### Authentication
1. **Register**: Create a new account by providing your name, email address, and password.
2. **Login**: Use your credentials.

### Task Management
1. **Create a task**: Click the "+ Add task" button.
2. **Edit a task**: Click the edit icon on any task.
3. **Complete a task**: Check the checkbox.
4. **Delete a task**: Click the trash can icon.
5. **Filter tasks**: Use the search bar and filter dropdowns.

### Email Notifications
When creating a task:
- ✉️ Instant email with task details
- ⏰ Email reminder after 1 minute
- ✅ Completion notification when a task is marked as complete
- 🗑️ Deletion notification

### Theme Switcher
- Tap the theme switcher in Settings
- Theme settings are saved automatically

### Data Export
- Go to Settings > Data Export
- Tap "Export to CSV" to download your tasks

## 🎨 Color Scheme
- **Primary Blue**: `#3B82F6`
- **Primary Dark**: `#1D4ED8`
- **Light Background**: `#F8FAFC`
- **Dark Background**: `#0F172A`
- **Light Card**: `#FFFFFF`
- **Dark Card**: `#1E293B`

## 📜 License
The project is distributed under the MIT license. Details in the LICENSE file.

**⭐ Star this repository if it helped you solve your problems!**