import os
import time
from flask import Flask, jsonify, request
import mysql.connector
from mysql.connector import Error

app = Flask(__name__)

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "database"),
    "port": int(os.getenv("DB_PORT", "3306")),
    "database": os.getenv("DB_NAME", "library_db"),
    "user": os.getenv("DB_USER", "library_user"),
    "password": os.getenv("DB_PASSWORD", "library_pass_change_me"),
}

def get_connection():
    return mysql.connector.connect(**DB_CONFIG)

def query_db(sql, params=None, fetch=False, commit=False):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(sql, params or ())
        result = cursor.fetchall() if fetch else cursor.lastrowid
        if commit:
            conn.commit()
        return result
    finally:
        cursor.close()
        conn.close()

@app.get("/api/health")
def health():
    try:
        query_db("SELECT 1")
        return jsonify(status="ok", database="connected")
    except Error:
        return jsonify(status="error", database="unavailable"), 503

@app.get("/api/dashboard")
def dashboard():
    row = query_db("""
        SELECT COUNT(*) AS total_books,
               COALESCE(SUM(available_copies), 0) AS available_copies,
               COALESCE(SUM(total_copies - available_copies), 0) AS issued_copies
        FROM books
    """, fetch=True)[0]
    return jsonify(row)

@app.get("/api/books")
def list_books():
    search = request.args.get("search", "").strip()
    if search:
        like = f"%{search}%"
        books = query_db("""
            SELECT * FROM books
            WHERE title LIKE %s OR author LIKE %s OR isbn LIKE %s
            ORDER BY id DESC
        """, (like, like, like), fetch=True)
    else:
        books = query_db("SELECT * FROM books ORDER BY id DESC", fetch=True)
    return jsonify(books)

@app.post("/api/books")
def add_book():
    data = request.get_json(silent=True) or {}
    required = ["title", "author"]
    if any(not str(data.get(k, "")).strip() for k in required):
        return jsonify(error="Title and author are required"), 400

    try:
        total = int(data.get("total_copies", 1))
        if total < 1:
            raise ValueError()
    except (TypeError, ValueError):
        return jsonify(error="Total copies must be a positive whole number"), 400

    book_id = query_db("""
        INSERT INTO books (title, author, isbn, category, total_copies, available_copies)
        VALUES (%s, %s, %s, %s, %s, %s)
    """, (
        data["title"].strip(), data["author"].strip(),
        data.get("isbn", "").strip(), data.get("category", "General").strip(),
        total, total
    ), commit=True)
    return jsonify(message="Book added", id=book_id), 201

@app.put("/api/books/<int:book_id>")
def update_book(book_id):
    data = request.get_json(silent=True) or {}
    existing = query_db("SELECT * FROM books WHERE id=%s", (book_id,), fetch=True)
    if not existing:
        return jsonify(error="Book not found"), 404

    old = existing[0]
    title = str(data.get("title", old["title"])).strip()
    author = str(data.get("author", old["author"])).strip()
    isbn = str(data.get("isbn", old["isbn"] or "")).strip()
    category = str(data.get("category", old["category"] or "General")).strip()
    try:
        total = int(data.get("total_copies", old["total_copies"]))
        issued = old["total_copies"] - old["available_copies"]
        if total < issued or total < 1:
            return jsonify(error=f"Total copies cannot be less than issued copies ({issued})"), 400
    except (TypeError, ValueError):
        return jsonify(error="Invalid total copies"), 400

    query_db("""
        UPDATE books SET title=%s, author=%s, isbn=%s, category=%s,
        total_copies=%s, available_copies=%s WHERE id=%s
    """, (title, author, isbn, category, total, total-issued, book_id), commit=True)
    return jsonify(message="Book updated")

@app.delete("/api/books/<int:book_id>")
def delete_book(book_id):
    book = query_db("SELECT * FROM books WHERE id=%s", (book_id,), fetch=True)
    if not book:
        return jsonify(error="Book not found"), 404
    if book[0]["available_copies"] != book[0]["total_copies"]:
        return jsonify(error="Return all issued copies before deleting this book"), 409
    query_db("DELETE FROM books WHERE id=%s", (book_id,), commit=True)
    return jsonify(message="Book deleted")

@app.post("/api/books/<int:book_id>/issue")
def issue_book(book_id):
    data = request.get_json(silent=True) or {}
    borrower = str(data.get("borrower", "")).strip()
    if not borrower:
        return jsonify(error="Borrower name is required"), 400

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        conn.start_transaction()
        cursor.execute("SELECT * FROM books WHERE id=%s FOR UPDATE", (book_id,))
        book = cursor.fetchone()
        if not book:
            conn.rollback()
            return jsonify(error="Book not found"), 404
        if book["available_copies"] < 1:
            conn.rollback()
            return jsonify(error="No available copies"), 409
        cursor.execute("UPDATE books SET available_copies=available_copies-1 WHERE id=%s", (book_id,))
        cursor.execute("INSERT INTO loans (book_id, borrower, status) VALUES (%s, %s, 'ISSUED')",
                       (book_id, borrower))
        conn.commit()
        return jsonify(message="Book issued", loan_id=cursor.lastrowid), 201
    except Error:
        conn.rollback()
        return jsonify(error="Could not issue book"), 500
    finally:
        cursor.close()
        conn.close()

@app.post("/api/loans/<int:loan_id>/return")
def return_book(loan_id):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        conn.start_transaction()
        cursor.execute("SELECT * FROM loans WHERE id=%s FOR UPDATE", (loan_id,))
        loan = cursor.fetchone()
        if not loan:
            conn.rollback()
            return jsonify(error="Loan not found"), 404
        if loan["status"] == "RETURNED":
            conn.rollback()
            return jsonify(error="This book has already been returned"), 409
        cursor.execute("UPDATE loans SET status='RETURNED', returned_at=CURRENT_TIMESTAMP WHERE id=%s",
                       (loan_id,))
        cursor.execute("UPDATE books SET available_copies=available_copies+1 WHERE id=%s",
                       (loan["book_id"],))
        conn.commit()
        return jsonify(message="Book returned")
    except Error:
        conn.rollback()
        return jsonify(error="Could not return book"), 500
    finally:
        cursor.close()
        conn.close()

@app.get("/api/loans")
def list_loans():
    loans = query_db("""
        SELECT loans.id, loans.book_id, books.title, loans.borrower,
               loans.status, loans.issued_at, loans.returned_at
        FROM loans JOIN books ON books.id=loans.book_id
        ORDER BY loans.id DESC
    """, fetch=True)
    for loan in loans:
        for key in ("issued_at", "returned_at"):
            if loan[key]:
                loan[key] = loan[key].isoformat(sep=" ", timespec="seconds")
    return jsonify(loans)

@app.errorhandler(404)
def not_found(_):
    return jsonify(error="Endpoint not found"), 404

@app.errorhandler(500)
def server_error(_):
    return jsonify(error="Internal server error"), 500
