-- ============================================================
-- Blockchain Certificate Verification System
-- MySQL Setup Script
-- Run this in phpMyAdmin (XAMPP) or MySQL CLI
-- ============================================================

CREATE DATABASE IF NOT EXISTS blockchain_cert_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE blockchain_cert_db;

-- (Django will auto-create all tables via migrations)
-- Just run this file to create the database, then run:
--   python manage.py migrate
-- to create all tables automatically.

-- ─────────────────────────────────────────────
-- If you want to manually inspect the tables after
-- running migrations, here is what Django creates:
-- ─────────────────────────────────────────────

-- authority         : University / Educational Authority accounts
-- company           : Company / Employer accounts
-- student           : Student accounts
-- certificate       : Issued certificates with blockchain hash
-- access_request    : Company's access requests to students
-- verification_log  : Audit trail of all verifications
-- django_session    : Django session storage

-- ─────────────────────────────────────────────
-- Optional: Grant permissions for the 'root' user
-- ─────────────────────────────────────────────

GRANT ALL PRIVILEGES ON blockchain_cert_db.* TO 'root'@'localhost';
FLUSH PRIVILEGES;
