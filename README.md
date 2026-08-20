<div align="center">
💳 Smart Subscription Tracker
Track, analyze, and optimize your recurring subscription spend
<p> <img src="https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python"/> <img src="https://img.shields.io/badge/Flask-000000?style=for-the-badge&logo=flask&logoColor=white" alt="Flask"/> <img src="https://img.shields.io/badge/MySQL-4479A1?style=for-the-badge&logo=mysql&logoColor=white" alt="MySQL"/> <img src="https://img.shields.io/badge/Chart.js-FF6384?style=for-the-badge&logo=chart.js&logoColor=white" alt="Chart.js"/> </p> </div> <br>
📖 Overview

A Flask + MySQL web app that centralizes all your subscriptions in one dashboard, tracks renewal dates, and uses a usage-based scoring engine to flag which subscriptions are worth keeping — and which aren't.

<br>
✨ Features
	
🔐 Auth	Secure login & registration with sessions
📊 Dashboard	Spend totals + category breakdown chart
🔔 Renewal Alerts	Color-coded countdowns (due soon / overdue)
🧠 Smart Scoring	Flags low-usage subscriptions & projects savings
📋 CRUD	Add, edit, and delete subscriptions
<br>
🧠 Recommendation Logic
Usage (days/mo)	Verdict
0–3	⚠️ Likely Unnecessary
4–10	💡 Low Usage
11+	✅ Frequently Used
<br>
🛠 Tech Stack

Python · Flask · MySQL · Jinja2 · Chart.js

<br>
⚙️ Quick Start
bash

# 1. Clone
git clone https://github.com/<your-username>/smart-subscription-tracker.git
cd smart-subscription-tracker

# 2. Install
pip install -r requirements.txt

# 3. Configure database credentials in database.py, then run
python app.py

Set up the database with users and subscriptions tables (see schema.sql), then visit http://localhost:5000.

<br>
🗺 Roadmap
 Password hashing (bcrypt)
 Email renewal reminders
 CSV/PDF export
 Dark mode
<br>
📄 License

MIT License

<br>
<div align="center">

Built to help you spend on what you actually use.

</div>
