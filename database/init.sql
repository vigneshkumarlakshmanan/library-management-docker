USE library_db;

CREATE TABLE IF NOT EXISTS books (
    id INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(200) NOT NULL,
    author VARCHAR(150) NOT NULL,
    isbn VARCHAR(30) UNIQUE,
    category VARCHAR(100) DEFAULT 'General',
    total_copies INT NOT NULL DEFAULT 1,
    available_copies INT NOT NULL DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CHECK (total_copies >= 0),
    CHECK (available_copies >= 0),
    CHECK (available_copies <= total_copies)
);

CREATE TABLE IF NOT EXISTS loans (
    id INT AUTO_INCREMENT PRIMARY KEY,
    book_id INT NOT NULL,
    borrower VARCHAR(150) NOT NULL,
    status ENUM('ISSUED', 'RETURNED') NOT NULL DEFAULT 'ISSUED',
    issued_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    returned_at TIMESTAMP NULL,
    CONSTRAINT fk_loans_books FOREIGN KEY (book_id) REFERENCES books(id)
);

INSERT IGNORE INTO books (title, author, isbn, category, total_copies, available_copies) VALUES
('The Pragmatic Programmer', 'Andrew Hunt & David Thomas', '9780201616224', 'Technology', 4, 4),
('Clean Code', 'Robert C. Martin', '9780132350884', 'Technology', 3, 3),
('Atomic Habits', 'James Clear', '9780735211292', 'Self Improvement', 5, 5),
('The Alchemist', 'Paulo Coelho', '9780061122415', 'Fiction', 2, 2),
('Wings of Fire', 'A. P. J. Abdul Kalam', '9788173711466', 'Biography', 3, 3);
