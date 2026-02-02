-- Optimized Construction Database Schema
SET SQL_MODE = "NO_AUTO_VALUE_ON_ZERO";
START TRANSACTION;
SET time_zone = "+00:00";

CREATE DATABASE IF NOT EXISTS `construction_db`;
USE `construction_db`;

-- Optimized users table
CREATE TABLE `users` (
    `user_id` INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    `username` VARCHAR(50) NOT NULL UNIQUE,
    `password_hash` VARCHAR(255) NOT NULL,
    `role` ENUM('admin','staff') NOT NULL DEFAULT 'staff',
    `last_login` DATETIME DEFAULT NULL,
    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    `updated_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX `idx_username` (`username`),
    INDEX `idx_role` (`role`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Optimized products table
CREATE TABLE `products` (
    `product_id` INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    `name` VARCHAR(100) NOT NULL,
    `description` TEXT,
    `price_per_unit` DECIMAL(10,2) NOT NULL CHECK (`price_per_unit` > 0),
    `current_stock` INT NOT NULL DEFAULT 0 CHECK (`current_stock` >= 0),
    `min_stock` INT NOT NULL DEFAULT 10 CHECK (`min_stock` >= 0),
    `unit` VARCHAR(20) NOT NULL,
    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    `updated_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX `idx_product_name` (`name`),
    INDEX `idx_product_stock` (`current_stock`),
    INDEX `idx_product_status` (`current_stock`, `min_stock`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Optimized customers table
CREATE TABLE `customers` (
    `id` INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    `name` VARCHAR(100) NOT NULL,
    `telephone` VARCHAR(20) NOT NULL,
    `email` VARCHAR(100),
    `address` TEXT,
    `destination` VARCHAR(255),
    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    `updated_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY `uk_customer_phone` (`telephone`),
    INDEX `idx_customer_name` (`name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Optimized orders table with fulfillment tracking
CREATE TABLE `orders` (
    `id` INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    `product_id` INT UNSIGNED NOT NULL,
    `quantity` INT NOT NULL CHECK (`quantity` > 0),
    `customer_id` INT UNSIGNED NOT NULL,
    `fulfilled_quantity` INT NOT NULL DEFAULT 0 CHECK (`fulfilled_quantity` >= 0),
    `status` ENUM('pending','partial','delivered','cancelled') DEFAULT 'pending',
    `status_notes` TEXT,
    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    `updated_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (`product_id`) REFERENCES `products`(`product_id`) ON DELETE RESTRICT ON UPDATE CASCADE,
    FOREIGN KEY (`customer_id`) REFERENCES `customers`(`id`) ON DELETE RESTRICT ON UPDATE CASCADE,
    INDEX `idx_order_status` (`status`),
    INDEX `idx_order_date` (`created_at`),
    INDEX `idx_order_customer` (`customer_id`),
    INDEX `idx_order_product` (`product_id`),
    CHECK (`fulfilled_quantity` <= `quantity`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Optimized sales table
CREATE TABLE `sales` (
    `sale_id` INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    `order_id` INT UNSIGNED DEFAULT NULL,
    `product_id` INT UNSIGNED NOT NULL,
    `quantity` INT NOT NULL CHECK (`quantity` > 0),
    `unit_price` DECIMAL(10,2) NOT NULL CHECK (`unit_price` > 0),
    `total_amount` DECIMAL(10,2) NOT NULL CHECK (`total_amount` > 0),
    `sale_date` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    `recorded_by` INT UNSIGNED NOT NULL,
    `payment_method` ENUM('cash','mobile_money','bank_transfer') DEFAULT 'cash',
    `notes` TEXT,
    FOREIGN KEY (`product_id`) REFERENCES `products`(`product_id`) ON DELETE RESTRICT ON UPDATE CASCADE,
    FOREIGN KEY (`recorded_by`) REFERENCES `users`(`user_id`) ON DELETE RESTRICT ON UPDATE CASCADE,
    FOREIGN KEY (`order_id`) REFERENCES `orders`(`id`) ON DELETE SET NULL ON UPDATE CASCADE,
    INDEX `idx_sale_date` (`sale_date`),
    INDEX `idx_sale_product` (`product_id`),
    INDEX `idx_sale_recorded` (`recorded_by`),
    INDEX `idx_sale_order` (`order_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Suppliers table
CREATE TABLE `suppliers` (
    `supplier_id` INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    `name` VARCHAR(100) NOT NULL,
    `contact` VARCHAR(50),
    `email` VARCHAR(100),
    `address` TEXT,
    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY `uk_supplier_name` (`name`),
    INDEX `idx_supplier_name` (`name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Purchases table
CREATE TABLE `purchases` (
    `purchase_id` INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    `supplier_id` INT UNSIGNED NOT NULL,
    `product_id` INT UNSIGNED NOT NULL,
    `quantity` INT NOT NULL CHECK (`quantity` > 0),
    `unit_price` DECIMAL(10,2) NOT NULL CHECK (`unit_price` > 0),
    `total_cost` DECIMAL(10,2) NOT NULL CHECK (`total_cost` > 0),
    `purchase_date` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    `received_by` INT UNSIGNED,
    `notes` TEXT,
    FOREIGN KEY (`supplier_id`) REFERENCES `suppliers`(`supplier_id`) ON DELETE RESTRICT ON UPDATE CASCADE,
    FOREIGN KEY (`product_id`) REFERENCES `products`(`product_id`) ON DELETE RESTRICT ON UPDATE CASCADE,
    FOREIGN KEY (`received_by`) REFERENCES `users`(`user_id`) ON DELETE SET NULL ON UPDATE CASCADE,
    INDEX `idx_purchase_date` (`purchase_date`),
    INDEX `idx_purchase_product` (`product_id`),
    INDEX `idx_purchase_supplier` (`supplier_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Production table
CREATE TABLE `production` (
    `production_id` INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    `product_id` INT UNSIGNED NOT NULL,
    `quantity_produced` INT NOT NULL CHECK (`quantity_produced` > 0),
    `cement_used` INT NOT NULL CHECK (`cement_used` > 0),
    `production_date` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    `recorded_by` INT UNSIGNED,
    `notes` TEXT,
    FOREIGN KEY (`product_id`) REFERENCES `products`(`product_id`) ON DELETE RESTRICT ON UPDATE CASCADE,
    FOREIGN KEY (`recorded_by`) REFERENCES `users`(`user_id`) ON DELETE SET NULL ON UPDATE CASCADE,
    INDEX `idx_production_date` (`production_date`),
    INDEX `idx_production_product` (`product_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Audit logs for security
CREATE TABLE `audit_logs` (
    `log_id` INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    `user_id` INT UNSIGNED NOT NULL,
    `action` VARCHAR(100) NOT NULL,
    `details` TEXT,
    `ip_address` VARCHAR(50),
    `user_agent` VARCHAR(255),
    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (`user_id`) REFERENCES `users`(`user_id`) ON DELETE CASCADE ON UPDATE CASCADE,
    INDEX `idx_audit_user` (`user_id`),
    INDEX `idx_audit_action` (`action`),
    INDEX `idx_audit_date` (`created_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Insert default data
INSERT INTO `users` (`username`, `password_hash`, `role`) VALUES
('admin', '$2y$10$BCvRVE5mBYs312QMpEotcOmtFYtRQP7G6ki1jACtXLZqtlZD3Ba7e', 'admin');

INSERT INTO `suppliers` (`name`, `contact`, `email`) VALUES
('General Supplier', 'N/A', 'N/A');

-- Create triggers for automation
DELIMITER $$

-- Auto-update product stock on sale
CREATE TRIGGER after_sale_insert
AFTER INSERT ON sales
FOR EACH ROW
BEGIN
    UPDATE products 
    SET current_stock = current_stock - NEW.quantity,
        updated_at = NOW()
    WHERE product_id = NEW.product_id;
END$$

-- Auto-update order fulfillment
CREATE TRIGGER after_sale_update_order
AFTER INSERT ON sales
FOR EACH ROW
BEGIN
    IF NEW.order_id IS NOT NULL THEN
        UPDATE orders 
        SET fulfilled_quantity = fulfilled_quantity + NEW.quantity,
            status = CASE 
                WHEN (fulfilled_quantity + NEW.quantity) >= quantity THEN 'delivered'
                WHEN (fulfilled_quantity + NEW.quantity) > 0 THEN 'partial'
                ELSE 'pending'
            END,
            updated_at = NOW()
        WHERE id = NEW.order_id;
    END IF;
END$$

-- Auto-update stock on purchase
CREATE TRIGGER after_purchase_insert
AFTER INSERT ON purchases
FOR EACH ROW
BEGIN
    UPDATE products 
    SET current_stock = current_stock + NEW.quantity,
        updated_at = NOW()
    WHERE product_id = NEW.product_id;
END$$

DELIMITER ;

COMMIT;