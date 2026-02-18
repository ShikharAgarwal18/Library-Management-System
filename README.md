# Library Management System

A web-based Library Management System developed using **Python (FastAPI)** and **SQLite**.  
This application helps manage books, members, users, issue/return operations, fine calculation, and reporting with secure authentication and role-based access control.

---

## 1. Project Overview

The Library Management System is designed to automate and simplify daily library operations.  
It provides separate access levels for **Admin** and **Users**, ensuring proper control, security, and structured data management.

The system supports book management, membership handling, issuing and returning books, fine calculation, and report generation in an organized and secure manner.

---

## 2. Features

- Admin and User Login
- Role-Based Access Control
- Maintenance Module (Admin Only)
- Book Management (Add, Update, Delete, View)
- Membership Management
- User Management
- Book Issue and Return
- Fine Calculation and Payment
- Reports Module
- Form Validations
- Secure Password Hashing

---

## 3. Tech Stack

**Backend:**  
- Python (FastAPI)

**Database:**  
- SQLite

**Frontend:**  
- HTML  
- CSS  
- JavaScript  

---

## 4. Folder Structure

Library_Management_System/
│
├── main.py
├── database.py
├── models.py
├── auth.py
├── requirements.txt
│
├── templates/
│ ├── login.html
│ ├── dashboard.html
│ ├── add_book.html
│ ├── issue_book.html
│ └── ...
│
└── static/
├── css/
├── js/
└── images/


---

## 5. Installation & Setup

### Step 1: (Optional) Create Virtual Environment

python -m venv venv


Activate it:

**Windows**
venv\Scripts\activate


**Mac/Linux**
source venv/bin/activate


### Step 2: Install Dependencies

pip install -r requirements.txt


---

## 6. How to Run the Project

Start the FastAPI server using:

uvicorn main:app --reload


Open your browser and go to:

http://127.0.0.1:8000


---

## 7. Login Credentials (Sample)

### Admin
Username: admin  
Password: admin123  

### User
Username: user1  
Password: user123  

*(Credentials are for demonstration purposes.)*

---

## 8. Usage Guide

### Admin Can:
- Manage books
- Manage memberships
- Manage users
- Access maintenance module
- Generate reports
- Monitor issued books
- Manage fine payments

### User Can:
- View available books
- Issue books
- Return books
- Pay fines
- View personal book history

---

## 9. Screenshots

(Add screenshots here if required)

- Login Page
- Admin Dashboard
- Book Management Page
- Issue/Return Module
- Reports Module

---

## 10. Future Enhancements

- Email notifications for due dates
- Online payment gateway integration
- Book reservation system
- Advanced reporting dashboard
- Deployment on cloud platform

---

## 11. Author & License

**Author:** Shikhar Agarwal  
**Roll No:** 2200540100144
**Course:** B.Tech CSE  
