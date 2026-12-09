-- ============================================================================
-- MarketDSA - MySQL Database Schema
-- Database: marketdsa_db
-- You can inspect or run this directly in MySQL Command Line:
--   mysql -u root -p < schema.sql
-- ============================================================================

CREATE DATABASE IF NOT EXISTS marketdsa_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE marketdsa_db;

-- 1. Users table (Customers & Admins)
CREATE TABLE IF NOT EXISTS users (
  id INT AUTO_INCREMENT PRIMARY KEY,
  username VARCHAR(64) NOT NULL UNIQUE,
  full_name VARCHAR(120) NOT NULL DEFAULT '',
  email VARCHAR(160) NOT NULL DEFAULT '',
  role ENUM('admin', 'user') NOT NULL DEFAULT 'user',
  salt VARCHAR(64) NOT NULL,
  password_hash VARCHAR(128) NOT NULL,
  balance DECIMAL(14, 2) NOT NULL DEFAULT 100000.00,
  status ENUM('active', 'disabled') NOT NULL DEFAULT 'active',
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  last_login TIMESTAMP NULL DEFAULT NULL
) ENGINE=InnoDB;

-- 2. Market Stocks Catalog
CREATE TABLE IF NOT EXISTS stocks (
  symbol VARCHAR(16) PRIMARY KEY,
  name VARCHAR(120) NOT NULL,
  sector VARCHAR(64) NOT NULL,
  price DECIMAL(12, 2) NOT NULL,
  change_pct DECIMAL(8, 2) NOT NULL DEFAULT 0.00,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- 3. Customer Portfolios (Per-User Stock Holdings)
CREATE TABLE IF NOT EXISTS portfolios (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  symbol VARCHAR(16) NOT NULL,
  qty INT NOT NULL,
  avg_buy_price DECIMAL(12, 2) NOT NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  UNIQUE KEY uq_user_symbol (user_id, symbol),
  CONSTRAINT fk_portfolio_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
  CONSTRAINT fk_portfolio_stock FOREIGN KEY (symbol) REFERENCES stocks(symbol) ON DELETE CASCADE
) ENGINE=InnoDB;

-- 4. Orders (Pending FIFO Queue & Executed Trade History)
CREATE TABLE IF NOT EXISTS orders (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  symbol VARCHAR(16) NOT NULL,
  side ENUM('BUY', 'SELL') NOT NULL,
  qty INT NOT NULL,
  price DECIMAL(12, 2) NOT NULL DEFAULT 0.00,
  total DECIMAL(14, 2) NOT NULL DEFAULT 0.00,
  status ENUM('PENDING', 'EXECUTED', 'CANCELLED') NOT NULL DEFAULT 'PENDING',
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  executed_at TIMESTAMP NULL DEFAULT NULL,
  CONSTRAINT fk_orders_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- 5. System Audit Logs (Logins, Registrations, Trades, Admin Maintenance)
CREATE TABLE IF NOT EXISTS audit_logs (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NULL,
  username VARCHAR(64) NOT NULL,
  role VARCHAR(16) NOT NULL,
  action VARCHAR(64) NOT NULL,
  details TEXT,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_audit_created (created_at)
) ENGINE=InnoDB;
