************************************************************************************************************************************************************
Dance Club Management System

A secure web-based application for managing dance club operations including artist profiles, attendance, injuries, performance statistics, and timetables.

************************************************************************************************************************************************************
## Features

- **User Authentication**: Login/logout with reCAPTCHA and rate limiting
- **Role-Based Access**: Director, Coach, and Artist roles with different permissions
- **Two-Factor Authentication**: Email OTP for directors
- **Artist Management**: Add, view, edit, and soft delete artists
- **Attendance Tracking**: Single and bulk attendance marking
- **Injury Records**: Track injuries with severity and recovery status
- **Performance Statistics**: Record and track performance metrics
- **Event Management**: Create and manage performance events
- **Timetable Management**: Upload and view PDF timetables
- **Audit Logging**: Track all user actions
- **CSV Export**: Export artists list and audit logs

## Technology Stack

- **Backend**: Django 5.2, Python 3.11
- **Database**: SQLite3
- **Frontend**: HTML5, CSS3, JavaScript
- **Security**: reCAPTCHA v2, PBKDF2, CSRF, 2FA

## Installation

### Prerequisites
- Python 3.11+
- Git

### Steps

Step 1 – Clone the Repository
	bash
	git clone https://github.com/Aswini2410/dance-club-management-system.git
	cd dance-club-management-system
Step 2 – Create Virtual Environment
	bash
	# On Windows
	python -m venv venv
	venv\Scripts\activate

	# On Mac/Linux
	python3 -m venv venv
	source venv/bin/activate

Step 3 – Install Dependencies
	 bash
	 pip install -r requirements.txt
Step 4 – Apply Migrations
	 bash
	 python manage.py makemigrations
	 python manage.py migrate

Step 5 – Create Superuser
	 bash
	 python manage.py createsuperuser

Step 6 – Run the Server
	 bash
	 python manage.py runserver

Step 7 – Access the Application
	Open your browser, Main Application: http://127.0.0.1:8000
			   Admin Panel: http://127.0.0.1:8000/admin

### Default Login Credentials
Role		Username	Password
Director	director	Coach@1234
Coach		coach1		Coach123!
Artist		artist1		miachen@1234

### User Roles
## Director
	Full access to all system features
	Manage artists, teams, staff
	View audit logs
	Upload timetables
	Export reports

## Coach
	View and manage assigned artists
	Mark attendance (single and bulk)
	Report and edit injuries
	View performance statistics
	View timetables

## Artist
	View only their own data
	View attendance records
	View injury history
	View performance statistics
	View timetables

### Security Features
Feature				Implementation
Password Hashing	  PBKDF2 (Django default)
Password Validation	  Minimum 10 characters, complexity rules
Password Strength Meter	  Real-time feedback
reCAPTCHA	          Google reCAPTCHA v2 on login
Rate Limiting	          5 failed attempts → 15-minute lockout
Session Security	  30-minute timeout, HttpOnly cookies
CSRF Protection	          CSRF tokens on all forms
2FA		       	  Email OTP for directors
Force Password Change	  First login redirects to change password
Audit Logging	          All CRUD actions logged with IP address
Soft Delete	          Artists archived, not permanently deleted
Role-Based Access	  Director, Coach, Artist permissions

### Project Structure
text
dance-club-management-system/
├── club/                          # Main application
│   ├── migrations/                # Database migrations
│   ├── templates/club/            # HTML templates
│   │   ├── welcome.html           # Welcome page
│   │   ├── login.html             # Login page
│   │   ├── dashboard.html         # Dashboard
│   │   ├── artist_list.html       # Artist management
│   │   ├── attendance_list.html   # Attendance tracking
│   │   ├── injury_list.html       # Injury records
│   │   ├── performance_list.html  # Performance statistics
│   │   └── timetable_pdf_list.html # Timetable management
│   ├── static/                    # CSS, JavaScript files
│   ├── models.py                  # Database models (15 entities)
│   ├── views.py                   # Business logic
│   ├── forms.py                   # Form validation
│   ├── urls.py                    # URL routing
│   ├── permissions.py             # Role-based access control
│   └── middleware.py              # Session timeout, security headers
├── config/                        # Project settings
│   ├── settings.py                # Django configuration
│   └── urls.py                    # Main URL routing
├── media/                         # Uploaded files (timetables)
├── db.sqlite3                     # SQLite database
├── manage.py                      # Django management script
├── requirements.txt               # Python dependencies
├── .gitignore                     # Git ignore rules
└── README.md                      # Project documentation


### Future Enhancements
Enhancement				Description
Mobile Application		Develop mobile app for coaches to mark attendance on the go
TOTP 2FA			Replace email OTP with Google Authenticator
Parent Portal			Allow parents to view their child's progress
Advanced Reports		Generate detailed performance reports and visual dashboards
Cloud Deployment		Deploy to AWS/Azure for scalability
Push Notifications		Send alerts for new injuries and event reminders
Calendar Integration		Sync with Google Calendar for events

Author
Aswini.N.C 

GitHub: @Aswini2410

License
This project was developed for educational purposes as part of a coursework assignment.

