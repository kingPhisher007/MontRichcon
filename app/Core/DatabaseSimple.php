<?php
namespace App\Core;

use mysqli;
use Exception;

class DatabaseSimple {
    private static $instance = null;
    private $conn;
    
    public static function getInstance() {
        if (self::$instance === null) {
            self::$instance = new self();
        }
        return self::$instance;
    }
    
    private function __construct() {
        $this->conn = new mysqli('localhost', 'root', '', 'construction_db');
        
        if ($this->conn->connect_error) {
            die("Connection failed: " . $this->conn->connect_error);
        }
        
        $this->conn->set_charset("utf8mb4");
    }
    
    // Simple query - returns mysqli_result
    public function query($sql) {
        $result = $this->conn->query($sql);
        if (!$result) {
            error_log("Query failed: " . $this->conn->error . " | SQL: " . $sql);
        }
        return $result;
    }
    
    // Get single row
    public function getRow($sql) {
        $result = $this->query($sql);
        if ($result && $result->num_rows > 0) {
            return $result->fetch_assoc();
        }
        return null;
    }
    
    // Get all rows
    public function getAll($sql) {
        $result = $this->query($sql);
        $rows = [];
        if ($result) {
            while ($row = $result->fetch_assoc()) {
                $rows[] = $row;
            }
        }
        return $rows;
    }
    
    // Execute query (for INSERT, UPDATE, DELETE)
    public function execute($sql) {
        return $this->conn->query($sql);
    }
    
    // Escape string
    public function escape($str) {
        return $this->conn->real_escape_string($str);
    }
    
    // Get last insert ID
    public function lastInsertId() {
        return $this->conn->insert_id;
    }
    
    // Get connection for manual use
    public function getConnection() {
        return $this->conn;
    }
}
