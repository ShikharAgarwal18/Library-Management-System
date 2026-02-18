"""
Main application module for Library Management System
"""
from fastapi import FastAPI, Request, Depends, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from datetime import datetime, timedelta, date
from starlette.middleware.sessions import SessionMiddleware
import uuid

from database import engine, get_db, Base
from models import (User, UserRole, Membership, Book, Transaction, Fine,
                    ItemType, MembershipStatus, TransactionStatus)
from auth import (get_password_hash, authenticate_user, get_current_user,
                  check_login, check_admin)

# Create database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Library Management System")
app.add_middleware(SessionMiddleware, secret_key="lms-secret-key-2024")
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


def gen_id(prefix: str) -> str:
    return f"{prefix}{uuid.uuid4().hex[:8].upper()}"


def create_default_admin():
    db = next(get_db())
    try:
        if not db.query(User).filter(User.username == "admin").first():
            db.add(User(
                username="admin",
                password_hash=get_password_hash("admin123"),
                name="System Administrator",
                role=UserRole.ADMIN
            ))
            db.commit()
    finally:
        db.close()


create_default_admin()

# ─────────────────────────────────────────────
# AUTH
# ─────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
async def root(request: Request):
    return RedirectResponse(url="/login")


@app.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})


@app.post("/login")
async def login(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db)
):
    user = authenticate_user(db, username, password)
    if not user:
        return templates.TemplateResponse(
            "login.html",
            {"request": request, "error": "Invalid username or password"}
        )
    request.session["user_id"] = user.id
    request.session["user_role"] = user.role.value
    request.session["user_name"] = user.name
    if user.role == UserRole.ADMIN:
        return RedirectResponse(url="/admin/dashboard", status_code=303)
    return RedirectResponse(url="/user/dashboard", status_code=303)


@app.get("/logout")
async def logout(request: Request):
    request.session.clear()
    return RedirectResponse(url="/login")


# ─────────────────────────────────────────────
# DASHBOARDS
# ─────────────────────────────────────────────

@app.get("/admin/dashboard", response_class=HTMLResponse)
async def admin_dashboard(request: Request, db: Session = Depends(get_db)):
    r = check_admin(request)
    if r: return r
    user = get_current_user(request, db)
    return templates.TemplateResponse("admin_dashboard.html", {
        "request": request,
        "user": user,
        "total_books": db.query(Book).count(),
        "total_members": db.query(User).count(),
        "issued_books": db.query(Transaction).filter(Transaction.status == TransactionStatus.ISSUED).count(),
        "pending_fines": db.query(Fine).filter(Fine.is_paid == False).count(),
    })


@app.get("/user/dashboard", response_class=HTMLResponse)
async def user_dashboard(request: Request, db: Session = Depends(get_db)):
    r = check_login(request)
    if r: return r
    user = get_current_user(request, db)
    my_books = db.query(Transaction).filter(
        Transaction.user_id == user.id,
        Transaction.status == TransactionStatus.ISSUED
    ).count()
    my_fines = db.query(Fine).join(Transaction).filter(
        Transaction.user_id == user.id,
        Fine.is_paid == False
    ).count()
    return templates.TemplateResponse("user_dashboard.html", {
        "request": request, "user": user,
        "my_books": my_books, "my_fines": my_fines
    })


# ─────────────────────────────────────────────
# BOOKS (MAINTENANCE)
# ─────────────────────────────────────────────

@app.get("/admin/books/add", response_class=HTMLResponse)
async def add_book_page(request: Request):
    r = check_admin(request)
    if r: return r
    return templates.TemplateResponse("add_book.html", {"request": request})


@app.post("/admin/books/add")
async def add_book(
    request: Request,
    item_type: str = Form(...),
    title: str = Form(...),
    author: str = Form(...),
    isbn: str = Form(...),
    publisher: str = Form(...),
    publication_year: int = Form(...),
    category: str = Form(...),
    availability_status: str = Form("available"),
    db: Session = Depends(get_db)
):
    r = check_admin(request)
    if r: return r

    if not all([title.strip(), author.strip(), isbn.strip(), publisher.strip(), category.strip()]):
        return templates.TemplateResponse("add_book.html", {
            "request": request,
            "error": "All fields are required. Please fill in all details."
        })

    if db.query(Book).filter(Book.isbn == isbn).first():
        return templates.TemplateResponse("add_book.html", {
            "request": request,
            "error": f"A book/movie with ISBN '{isbn}' already exists."
        })

    avail = 1 if availability_status == "available" else 0
    book = Book(
        item_type=ItemType.BOOK if item_type == "book" else ItemType.MOVIE,
        title=title, author=author, isbn=isbn, publisher=publisher,
        publication_year=publication_year, category=category,
        quantity=1, available_quantity=avail
    )
    db.add(book)
    db.commit()
    return templates.TemplateResponse("add_book.html", {
        "request": request,
        "success": f"'{title}' has been added successfully."
    })


@app.get("/admin/books/update", response_class=HTMLResponse)
async def update_book_page(request: Request, isbn: str = None, db: Session = Depends(get_db)):
    r = check_admin(request)
    if r: return r
    book = None
    error = None
    if isbn:
        book = db.query(Book).filter(Book.isbn == isbn).first()
        if not book:
            error = f"No book/movie found with ISBN '{isbn}'."
    return templates.TemplateResponse("update_book.html", {
        "request": request, "book": book, "error": error
    })


@app.post("/admin/books/update")
async def update_book(
    request: Request,
    original_isbn: str = Form(...),
    item_type: str = Form(...),
    title: str = Form(...),
    author: str = Form(...),
    isbn: str = Form(...),
    publisher: str = Form(...),
    publication_year: int = Form(...),
    category: str = Form(...),
    availability_status: str = Form("available"),
    db: Session = Depends(get_db)
):
    r = check_admin(request)
    if r: return r

    book = db.query(Book).filter(Book.isbn == original_isbn).first()
    if not book:
        return templates.TemplateResponse("update_book.html", {
            "request": request, "error": "Book not found. Please search again."
        })

    if not all([title.strip(), author.strip(), isbn.strip(), publisher.strip(), category.strip()]):
        return templates.TemplateResponse("update_book.html", {
            "request": request, "book": book,
            "error": "All fields are required."
        })

    if isbn != original_isbn and db.query(Book).filter(Book.isbn == isbn).first():
        return templates.TemplateResponse("update_book.html", {
            "request": request, "book": book,
            "error": "This ISBN/UPC is already used by another item."
        })

    book.item_type = ItemType.BOOK if item_type == "book" else ItemType.MOVIE
    book.title = title
    book.author = author
    book.isbn = isbn
    book.publisher = publisher
    book.publication_year = publication_year
    book.category = category
    # Update availability based on status radio
    book.available_quantity = 1 if availability_status == "available" else 0
    db.commit()

    return templates.TemplateResponse("update_book.html", {
        "request": request, "book": book,
        "success": f"'{title}' updated successfully."
    })


# ─────────────────────────────────────────────
# MEMBERSHIPS (MAINTENANCE)
# ─────────────────────────────────────────────

@app.get("/admin/memberships/add", response_class=HTMLResponse)
async def add_membership_page(request: Request):
    r = check_admin(request)
    if r: return r
    return templates.TemplateResponse("add_membership.html", {"request": request})


@app.post("/admin/memberships/add")
async def add_membership(
    request: Request,
    username: str = Form(...),
    duration: str = Form("6"),
    db: Session = Depends(get_db)
):
    r = check_admin(request)
    if r: return r

    user = db.query(User).filter(User.username == username).first()
    if not user:
        return templates.TemplateResponse("add_membership.html", {
            "request": request,
            "error": f"No user found with username '{username}'."
        })

    active = db.query(Membership).filter(
        Membership.user_id == user.id,
        Membership.status == MembershipStatus.ACTIVE
    ).first()
    if active:
        return templates.TemplateResponse("add_membership.html", {
            "request": request,
            "error": f"User '{username}' already has an active membership (#{active.membership_number})."
        })

    months = int(duration) if duration in ("6", "12", "24") else 6
    end_date = datetime.now() + timedelta(days=30 * months)
    membership = Membership(
        membership_number=gen_id("M"),
        user_id=user.id,
        end_date=end_date,
        duration_months=months,
        status=MembershipStatus.ACTIVE
    )
    db.add(membership)
    db.commit()
    return templates.TemplateResponse("add_membership.html", {
        "request": request,
        "success": f"Membership added for '{user.name}'. No: {membership.membership_number}"
    })


@app.get("/admin/memberships/update", response_class=HTMLResponse)
async def update_membership_page(
    request: Request,
    membership_number: str = None,
    username: str = None,
    search_by: str = "username",
    db: Session = Depends(get_db)
):
    r = check_admin(request)
    if r: return r
    membership = None
    error = None

    if username:
        # Search by username → find their active (or most recent) membership
        user = db.query(User).filter(User.username == username).first()
        if not user:
            error = f"No user found with username '{username}'."
        else:
            membership = db.query(Membership).filter(
                Membership.user_id == user.id
            ).order_by(Membership.id.desc()).first()
            if not membership:
                error = f"No membership found for user '{username}'."
    elif membership_number:
        membership = db.query(Membership).filter(
            Membership.membership_number == membership_number
        ).first()
        if not membership:
            error = f"No membership found with number '{membership_number}'."

    return templates.TemplateResponse("update_membership.html", {
        "request": request, "membership": membership, "error": error
    })



@app.post("/admin/memberships/update")
async def update_membership(
    request: Request,
    membership_number: str = Form(...),
    action: str = Form(...),
    extend_months: str = Form("6"),
    db: Session = Depends(get_db)
):
    r = check_admin(request)
    if r: return r

    membership = db.query(Membership).filter(
        Membership.membership_number == membership_number
    ).first()
    if not membership:
        return templates.TemplateResponse("update_membership.html", {
            "request": request, "error": "Membership not found."
        })

    if action == "extend":
        months = int(extend_months) if extend_months in ("6", "12", "24") else 6
        base = membership.end_date if membership.status == MembershipStatus.ACTIVE else datetime.now()
        membership.end_date = base + timedelta(days=30 * months)
        membership.duration_months += months
        membership.status = MembershipStatus.ACTIVE
        db.commit()
        return templates.TemplateResponse("update_membership.html", {
            "request": request, "membership": membership,
            "success": f"Membership extended by {months} months."
        })
    elif action == "cancel":
        membership.status = MembershipStatus.CANCELLED
        db.commit()
        return templates.TemplateResponse("update_membership.html", {
            "request": request, "membership": membership,
            "success": "Membership cancelled."
        })

    return RedirectResponse(url="/admin/dashboard", status_code=303)


# ─────────────────────────────────────────────
# USER MANAGEMENT (MAINTENANCE)
# ─────────────────────────────────────────────

@app.get("/admin/users", response_class=HTMLResponse)
async def user_management_page(
    request: Request,
    lookup_username: str = None,
    active_tab_param: str = None,
    db: Session = Depends(get_db)
):
    r = check_admin(request)
    if r: return r

    users = db.query(User).all()
    existing_user = None
    lookup_error = None
    active_tab = active_tab_param or "new"

    if lookup_username:
        existing_user = db.query(User).filter(User.username == lookup_username).first()
        if not existing_user:
            lookup_error = f"No user found with username '{lookup_username}'."
        active_tab = "existing"

    return templates.TemplateResponse("user_management.html", {
        "request": request,
        "users": users,
        "existing_user": existing_user,
        "lookup_error": lookup_error,
        "lookup_username": lookup_username or "",
        "active_tab": active_tab
    })


@app.post("/admin/users/add")
async def add_user(
    request: Request,
    name: str = Form(...),
    username: str = Form(...),
    password: str = Form(...),
    role: str = Form("user"),
    db: Session = Depends(get_db)
):
    r = check_admin(request)
    if r: return r

    users = db.query(User).all()

    if not name.strip():
        return templates.TemplateResponse("user_management.html", {
            "request": request, "users": users, "active_tab": "new",
            "error": "Name is required."
        })
    if not username.strip():
        return templates.TemplateResponse("user_management.html", {
            "request": request, "users": users, "active_tab": "new",
            "error": "Username is required."
        })
    if not password or len(password) < 6:
        return templates.TemplateResponse("user_management.html", {
            "request": request, "users": users, "active_tab": "new",
            "error": "Password must be at least 6 characters."
        })
    if db.query(User).filter(User.username == username).first():
        return templates.TemplateResponse("user_management.html", {
            "request": request, "users": users, "active_tab": "new",
            "error": f"Username '{username}' already exists."
        })

    new_user = User(
        username=username,
        password_hash=get_password_hash(password),
        name=name,
        role=UserRole.ADMIN if role == "admin" else UserRole.USER
    )
    db.add(new_user)
    db.commit()
    users = db.query(User).all()
    return templates.TemplateResponse("user_management.html", {
        "request": request, "users": users, "active_tab": "new",
        "success": f"User '{name}' added successfully."
    })


@app.post("/admin/users/update")
async def update_user(
    request: Request,
    username: str = Form(...),
    role: str = Form("user"),
    is_active: str = Form(None),
    db: Session = Depends(get_db)
):
    r = check_admin(request)
    if r: return r

    user = db.query(User).filter(User.username == username).first()
    users = db.query(User).all()
    if not user:
        return templates.TemplateResponse("user_management.html", {
            "request": request, "users": users, "active_tab": "existing",
            "error": f"User '{username}' not found."
        })

    user.role = UserRole.ADMIN if role == "admin" else UserRole.USER
    user.is_active = (is_active == "on")
    db.commit()
    users = db.query(User).all()
    return templates.TemplateResponse("user_management.html", {
        "request": request, "users": users,
        "existing_user": user, "active_tab": "existing",
        "success": f"User '{user.name}' updated successfully."
    })


# ─────────────────────────────────────────────
# TRANSACTIONS
# ─────────────────────────────────────────────

@app.get("/transactions/search", response_class=HTMLResponse)
async def search_book_page(request: Request):
    r = check_login(request)
    if r: return r
    return templates.TemplateResponse("search_book.html", {"request": request})


@app.post("/transactions/search")
async def search_book(
    request: Request,
    search_by: str = Form(None),
    search_value: str = Form(None),
    db: Session = Depends(get_db)
):
    r = check_login(request)
    if r: return r

    has_filter = bool(search_by and search_by.strip())
    has_value = bool(search_value and search_value.strip())

    if not has_filter and not has_value:
        return templates.TemplateResponse("search_book.html", {
            "request": request,
            "error": "Please enter a search term or select a filter category before searching."
        })

    if not has_filter:
        search_by = "title"
    if not has_value:
        search_value = ""

    q = db.query(Book)
    if search_by == "title":
        q = q.filter(Book.title.ilike(f"%{search_value}%"))
    elif search_by == "author":
        q = q.filter(Book.author.ilike(f"%{search_value}%"))
    elif search_by == "isbn":
        q = q.filter(Book.isbn.ilike(f"%{search_value}%"))
    elif search_by == "category":
        q = q.filter(Book.category.ilike(f"%{search_value}%"))

    books = [b for b in q.all() if b.available_quantity > 0]

    return templates.TemplateResponse("search_book.html", {
        "request": request,
        "books": books,
        "search_by": search_by,
        "search_value": search_value,
        "no_results": len(books) == 0
    })


@app.get("/transactions/issue", response_class=HTMLResponse)
async def issue_book_page(request: Request, book_id: int = None, db: Session = Depends(get_db)):
    r = check_login(request)
    if r: return r
    book = None
    error = None
    if book_id:
        book = db.query(Book).filter(Book.id == book_id).first()
        if not book:
            error = "Book not found. Please search again."
    today = date.today().isoformat()
    default_return = (date.today() + timedelta(days=15)).isoformat()
    return templates.TemplateResponse("issue_book.html", {
        "request": request, "book": book,
        "today": today, "default_return": default_return, "error": error
    })


@app.post("/transactions/issue")
async def issue_book(
    request: Request,
    book_id: int = Form(...),
    issue_date: str = Form(...),
    return_date: str = Form(...),
    remarks: str = Form(None),
    db: Session = Depends(get_db)
):
    r = check_login(request)
    if r: return r

    today = date.today().isoformat()
    default_return = (date.today() + timedelta(days=15)).isoformat()
    book = db.query(Book).filter(Book.id == book_id).first()

    def err(msg):
        return templates.TemplateResponse("issue_book.html", {
            "request": request, "book": book,
            "today": today, "default_return": default_return, "error": msg
        })

    if not book:
        return err("Book not found.")
    if book.available_quantity <= 0:
        return err("This book is currently not available.")

    try:
        issue_dt = datetime.strptime(issue_date, "%Y-%m-%d").date()
        return_dt = datetime.strptime(return_date, "%Y-%m-%d").date()
    except ValueError:
        return err("Invalid date. Please use the date picker.")

    if issue_dt < date.today():
        return err("Issue date cannot be in the past.")
    if return_dt < issue_dt:
        return err("Return date cannot be before the issue date.")
    if return_dt > issue_dt + timedelta(days=15):
        return err(f"Return date cannot be more than 15 days from issue date.")

    user = get_current_user(request, db)
    transaction = Transaction(
        transaction_number=gen_id("T"),
        book_id=book.id,
        user_id=user.id,
        serial_number=f"{book.isbn}-{book.quantity - book.available_quantity + 1}",
        issue_date=issue_dt,
        due_date=return_dt,
        status=TransactionStatus.ISSUED,
        remarks=remarks
    )
    book.available_quantity -= 1
    db.add(transaction)
    db.commit()

    return templates.TemplateResponse("issue_book.html", {
        "request": request,
        "today": today, "default_return": default_return,
        "success": f"'{book.title}' issued! Transaction No: {transaction.transaction_number}"
    })


@app.get("/transactions/return", response_class=HTMLResponse)
async def return_book_page(
    request: Request, transaction_id: int = None, db: Session = Depends(get_db)
):
    r = check_login(request)
    if r: return r

    transaction = None
    error = None
    default_return = date.today().isoformat()

    if transaction_id:
        transaction = db.query(Transaction).filter(Transaction.id == transaction_id).first()
        if not transaction:
            error = "No transaction found with that ID."
        elif transaction.status == TransactionStatus.RETURNED:
            error = "This book has already been returned."
            transaction = None
        else:
            default_return = transaction.due_date.date().isoformat()

    return templates.TemplateResponse("return_book.html", {
        "request": request,
        "transaction": transaction,
        "error": error,
        "today": date.today().isoformat(),
        "default_return": default_return
    })


@app.post("/transactions/return")
async def return_book(
    request: Request,
    transaction_id: int = Form(...),
    serial_number: str = Form(...),
    return_date: str = Form(...),
    db: Session = Depends(get_db)
):
    r = check_login(request)
    if r: return r

    transaction = db.query(Transaction).filter(Transaction.id == transaction_id).first()

    def err(msg, txn=None):
        return templates.TemplateResponse("return_book.html", {
            "request": request,
            "transaction": txn or transaction,
            "error": msg,
            "today": date.today().isoformat(),
            "default_return": (transaction.due_date.date().isoformat() if transaction else date.today().isoformat())
        })

    if not transaction:
        return err("Transaction not found.")
    if not serial_number.strip():
        return err("Serial Number is required.")

    try:
        return_dt = datetime.strptime(return_date, "%Y-%m-%d").date()
    except ValueError:
        return err("Invalid return date.")

    # Save serial number
    transaction.serial_number = serial_number.strip()

    # Calculate / update fine
    fine = db.query(Fine).filter(Fine.transaction_id == transaction.id).first()
    fine_amount = 0.0
    if return_dt > transaction.due_date.date():
        days_overdue = (return_dt - transaction.due_date.date()).days
        fine_amount = days_overdue * 10.0

    if fine:
        fine.amount = fine_amount
    else:
        fine = Fine(transaction_id=transaction.id, amount=fine_amount)
        db.add(fine)

    db.commit()

    # Always redirect to fine-pay page (even if fine=0)
    return RedirectResponse(
        url=f"/transactions/fine-pay?transaction_id={transaction.id}&return_date={return_date}",
        status_code=303
    )


@app.get("/transactions/fine-pay", response_class=HTMLResponse)
async def fine_pay_page(
    request: Request,
    transaction_id: int = None,
    return_date: str = None,
    db: Session = Depends(get_db)
):
    r = check_login(request)
    if r: return r

    transaction = None
    fine = None
    if transaction_id:
        transaction = db.query(Transaction).filter(Transaction.id == transaction_id).first()
        if transaction:
            fine = db.query(Fine).filter(Fine.transaction_id == transaction.id).first()

    effective_return = return_date or (
        transaction.due_date.date().isoformat() if transaction else date.today().isoformat()
    )

    return templates.TemplateResponse("fine_pay.html", {
        "request": request,
        "transaction": transaction,
        "fine": fine,
        "return_date": effective_return
    })


@app.post("/transactions/fine-pay")
async def fine_pay(
    request: Request,
    transaction_id: int = Form(...),
    fine_id: int = Form(...),
    return_date: str = Form(...),
    fine_paid: str = Form(None),
    remarks: str = Form(None),
    db: Session = Depends(get_db)
):
    r = check_login(request)
    if r: return r

    fine = db.query(Fine).filter(Fine.id == fine_id).first()
    transaction = db.query(Transaction).filter(Transaction.id == transaction_id).first()

    def err(msg):
        return templates.TemplateResponse("fine_pay.html", {
            "request": request,
            "transaction": transaction,
            "fine": fine,
            "return_date": return_date,
            "error": msg
        })

    if not fine or not transaction:
        return err("Transaction or fine record not found.")

    if fine.amount > 0 and fine_paid != "on":
        return err("Please check 'Fine Paid' to confirm payment before completing the return.")

    try:
        return_dt = datetime.strptime(return_date, "%Y-%m-%d").date()
    except ValueError:
        return_dt = date.today()

    fine.is_paid = True
    fine.paid_date = datetime.now()
    fine.remarks = remarks
    transaction.return_date = return_dt
    transaction.status = TransactionStatus.RETURNED

    book = db.query(Book).filter(Book.id == transaction.book_id).first()
    if book:
        book.available_quantity += 1

    db.commit()

    msg = "Book returned successfully!" if fine.amount == 0 else "Fine paid and book returned successfully!"
    return templates.TemplateResponse("fine_pay.html", {
        "request": request,
        "transaction": transaction,
        "fine": fine,
        "return_date": return_date,
        "success": msg
    })


# ─────────────────────────────────────────────
# REPORTS
# ─────────────────────────────────────────────

@app.get("/reports", response_class=HTMLResponse)
async def reports_page(
    request: Request,
    report_type: str = "issued",
    db: Session = Depends(get_db)
):
    r = check_login(request)
    if r: return r

    user = get_current_user(request, db)
    data = []

    if report_type == "issued":
        q = db.query(Transaction).filter(Transaction.status == TransactionStatus.ISSUED)
        if user.role == UserRole.USER:
            q = q.filter(Transaction.user_id == user.id)
        data = q.all()
    elif report_type == "returned":
        q = db.query(Transaction).filter(Transaction.status == TransactionStatus.RETURNED)
        if user.role == UserRole.USER:
            q = q.filter(Transaction.user_id == user.id)
        data = q.all()
    elif report_type == "fines":
        q = db.query(Fine).filter(Fine.is_paid == False)
        if user.role == UserRole.USER:
            q = q.join(Transaction).filter(Transaction.user_id == user.id)
        data = q.all()
    elif report_type == "members":
        if user.role == UserRole.ADMIN:
            data = db.query(User).all()
        else:
            data = [user]

    return templates.TemplateResponse("reports.html", {
        "request": request,
        "report_type": report_type,
        "data": data,
        "user": user
    })


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)