-- =====================================================
--  Fixora – MySQL schema
--  Run this whole file in MySQL Workbench (Ctrl+Shift+Enter)
-- =====================================================
CREATE DATABASE IF NOT EXISTS fixora_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE fixora_db;

CREATE TABLE IF NOT EXISTS students (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    name          VARCHAR(100) NOT NULL,
    email         VARCHAR(120) NOT NULL UNIQUE,
    roll_no       VARCHAR(30)  NOT NULL UNIQUE,
    department    VARCHAR(100) NOT NULL,
    phone         VARCHAR(15)  NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    created_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS admins (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    name          VARCHAR(100) NOT NULL,
    email         VARCHAR(120) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    created_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS staff (
    id             INT AUTO_INCREMENT PRIMARY KEY,
    name           VARCHAR(100) NOT NULL,
    email          VARCHAR(120) NOT NULL UNIQUE,
    phone          VARCHAR(15)  NOT NULL,
    specialization VARCHAR(100) NOT NULL,
    password_hash  VARCHAR(255) NOT NULL,
    is_active      TINYINT(1) NOT NULL DEFAULT 1,
    created_at     TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS complaints (
    id                 INT AUTO_INCREMENT PRIMARY KEY,
    student_id         INT NOT NULL,
    category           VARCHAR(60)  NOT NULL,
    title              VARCHAR(150) NOT NULL,
    description        TEXT NOT NULL,
    location           VARCHAR(150) NOT NULL,
    image              VARCHAR(255) NULL,
    status             ENUM('Submitted','Under Review','Assigned','In Progress','Resolved','Rejected')
                       NOT NULL DEFAULT 'Submitted',
    assigned_staff_id  INT NULL,
    admin_remarks      TEXT NULL,
    resolution_remarks TEXT NULL,
    created_at         TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at         TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    resolved_at        TIMESTAMP NULL DEFAULT NULL,
    CONSTRAINT fk_complaint_student FOREIGN KEY (student_id)
        REFERENCES students(id) ON DELETE CASCADE,
    CONSTRAINT fk_complaint_staff FOREIGN KEY (assigned_staff_id)
        REFERENCES staff(id) ON DELETE SET NULL,
    INDEX idx_status (status),
    INDEX idx_student (student_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS complaint_history (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    complaint_id    INT NOT NULL,
    status          VARCHAR(30) NOT NULL,
    remarks         TEXT NULL,
    changed_by_role VARCHAR(20) NOT NULL,
    changed_by_name VARCHAR(100) NOT NULL,
    changed_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_history_complaint FOREIGN KEY (complaint_id)
        REFERENCES complaints(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- The default admin (admin@fixora.com / admin123) is created automatically
-- with a securely hashed password the first time you run:  python app.py
