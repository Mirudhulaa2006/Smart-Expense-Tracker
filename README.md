# PennyWise – Smart Personal Expense Tracker

A moderate-level full-stack web application built with **Python, Flask, SQLite, HTML, CSS, JavaScript and Chart.js**. PennyWise lets users securely manage income and expenses, understand spending patterns, and view a financial dashboard.

## Features

- User registration and login with Werkzeug password hashing.
- Session-based authentication and basic CSRF protection for form submissions.
- User-specific income and expense records (each query is scoped to the logged-in user).
- Add, edit and delete transactions.
- Categories including Food, Travel, Shopping, Bills, Salary, Freelance, Health and more.
- Dashboard with total income, expenses and current balance.
- Monthly income vs. expense bar chart.
- Category-wise expense doughnut chart.
- Responsive layout for desktop and mobile.

## Tech stack

| Layer | Technology |
|---|---|
| Backend | Python, Flask |
| Database | SQLite |
| Frontend | HTML, CSS, JavaScript |
| Charts | Chart.js |
| Password security | Werkzeug password hashing |

## Run locally in VS Code (without activating a virtual environment)

You can run PennyWise directly from the VS Code terminal. **No `venv` creation or activation is required.**

### 1. Open the project

- Extract the downloaded ZIP.
- Open the `PennyWise` folder in VS Code.
- Open **Terminal → New Terminal**.

### 2. Install Flask

Choose the command for your operating system:

**Windows**
```powershell
py -m pip install Flask
```

**macOS / Linux**
```bash
python3 -m pip install --user Flask
```

If macOS/Linux reports that the Python installation is externally managed, use a Python installation from python.org or your operating system's supported package manager, then run the matching install command. Avoid forcing packages into a system-managed Python installation.

### 3. Start the application

**Windows**
```powershell
py app.py
```

**macOS / Linux**
```bash
python3 app.py
```

### 4. Open PennyWise

Visit **http://127.0.0.1:5000** in your browser, register an account, and start adding income and expenses.

The app creates its SQLite database automatically when it starts. Keep the terminal open while using the application; press `Ctrl + C` to stop it.

### Optional: set a secure secret key

For local learning, the app has a development fallback secret. Before deployment, set your own strong secret key.

**Windows PowerShell**
```powershell
$env:SECRET_KEY = "paste-a-long-random-secret-here"
py app.py
```

**macOS / Linux**
```bash
export SECRET_KEY="paste-a-long-random-secret-here"
python3 app.py
```

## Project structure

```text
PennyWise/
├── app.py
├── requirements.txt
├── README.md
├── .env.example
├── .gitignore
├── templates/
│   ├── base.html
│   ├── login.html
│   ├── register.html
│   ├── dashboard.html
│   ├── transactions.html
│   ├── transaction_form.html
│   └── error.html
├── static/
│   └── css/
│       └── style.css
└── tests/
```

## Database design

**users**
- `id` – primary key
- `username` – unique username
- `email` – unique email
- `password_hash` – hashed password (never store plain-text passwords)

**transactions**
- `id` – primary key
- `user_id` – foreign key to `users.id`
- `kind` – `income` or `expense`
- `amount` – positive numeric amount
- `category`, `description`, `transaction_date`

Every transaction read, update and delete is restricted by the authenticated user's ID.

## Screenshots to add to your GitHub README

After running the app, take screenshots of:
1. Login / registration page
2. Dashboard with sample income and expense data
3. Monthly comparison and category chart
4. Transaction list and add/edit form

Create a `screenshots/` folder and embed them in this README, for example:

```markdown
![PennyWise dashboard](screenshots/dashboard.png)
```

## Suggested future improvements

- Search, date filters and CSV export.
- Budget limits with alerts.
- Recurring transactions.
- Pagination and richer analytics.
- Automated tests and deployment configuration.

## Security and production notes

This is a portfolio / learning project, not a financial institution product. Before public deployment, set a strong `SECRET_KEY`, enable secure cookies behind HTTPS (`COOKIE_SECURE=1`), use a production WSGI server, add rate limiting and account recovery, and review validation, logging, backups and security headers. Do not commit `.env` files or your SQLite database.

## Author

**Your Name**  
GitHub: `https://github.com/YOUR-USERNAME`
