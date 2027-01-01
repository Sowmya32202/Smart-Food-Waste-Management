# Smart Food Waste Management and Donation Tracking System

## Features
- Restaurant, NGO and volunteer registration/login with hashed passwords
- Restaurant food donation listing
- NGO requests and restaurant approval/rejection
- Smart NGO matching (40% distance, 30% category, 30% capacity)
- Volunteer assignment
- Unique QR token and QR image generation
- Pickup verification by scanning the QR with a QR-reader app and entering the token
- Delivery completion and admin summary

## Windows installation
1. Install Python 3.12 and MySQL Server.
2. Open this folder in VS Code.
3. Terminal commands:
   ```powershell
   py -3.12 -m venv venv
   .\venv\Scripts\activate
   pip install -r requirements.txt
   ```
4. Run `schema.sql` in MySQL Workbench.
5. Copy `.env.example` to `.env`; enter your MySQL password and a long random SECRET_KEY.
6. Run `python app.py`.
7. Open http://127.0.0.1:5000

## Create admin account
Register an account for setup, then promote it in MySQL:
```sql
USE food_waste_db;
UPDATE users SET role='admin' WHERE email='your-admin-email@example.com';
```
There is no public admin registration.

## Demo sequence
Register restaurant, NGO and volunteer accounts. NGOs should enter capacity, accepted categories, and optional latitude/longitude. Restaurant posts a donation and opens NGO matching. NGO requests it. Restaurant approves. Volunteer accepts, opens the QR image, scans it with a QR reader and enters the token on the volunteer verification page. Volunteer marks delivery completed. Admin views the summary.

## File guide
- `app.py`: Flask routes, login, dashboards and workflow.
- `database.py`: MySQL connection.
- `schema.sql`: database and table definitions.
- `matching.py`: distance and weighted NGO matching.
- `requirements.txt`: Python packages.
- `.env.example`: configuration template; copy to `.env`.
- `static/style.css`: website styling.

## Notes
Coordinates are optional; if absent, matching uses a neutral distance score. This is an educational prototype, not production software. Add CSRF protection, rate limiting, HTTPS, secure cookie settings, audit logs, concurrency-safe transactions, robust validation and backups before real deployment. Pickup deadlines do not guarantee food safety; donors and recipients must check storage, preparation time, allergens and safe transport.
