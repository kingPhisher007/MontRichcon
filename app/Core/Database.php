<?php
namespace App\Core;

use mysqli;
use Exception;

class Database {
    private static $instance = null;
    private $connection;
    private $error;
    
    public static function getInstance() {
        if (self::$instance === null) {
            self::$instance = new self();
        }
        return self::$instance;
    }
    
    private function __construct() {
        $config = [
            'host' => 'localhost',
            'username' => 'root',
            'password' => '',
            'database' => 'construction_db',
            'charset' => 'utf8mb4'
        ];
        
        try {
            $this->connection = new mysqli(
                $config['host'],
                $config['username'],
                $config['password'],
                $config['database']
            );
            
            if ($this->connection->connect_error) {
                throw new Exception("Connection failed: " . $this->connection->connect_error);
            }
            
            $this->connection->set_charset($config['charset']);
            
        } catch (Exception $e) {
            throw new Exception("Database connection failed: " . $e->getMessage());
        }
    }
    
    public function query($sql, $params = []) {
        try {
            if (empty($params)) {
                $result = $this->connection->query($sql);
                if (!$result && $this->connection->error) {
                    throw new Exception("Query failed: " . $this->connection->error . " | SQL: " . $sql);
                }
                return $result;
            }
            
            $stmt = $this->connection->prepare($sql);
            if (!$stmt) {
                throw new Exception("Prepare failed: " . $this->connection->error . " | SQL: " . $sql);
            }
            
            if (!empty($params)) {
                $types = '';
                $values = [];
                
                foreach ($params as $param) {
                    if (is_int($param)) {
                        $types .= 'i';
                    } elseif (is_float($param)) {
                        $types .= 'd';
                    } else {
                        $types .= 's';
                    }
                    $values[] = $param;
                }
                
                $stmt->bind_param($types, ...$values);
            }
            
            $stmt->execute();
            return $stmt;
            
        } catch (Exception $e) {
            $this->error = $e->getMessage();
            error_log("Database Error: " . $e->getMessage());
            throw $e;
        }
    }
    
    // FIXED: mysqlnd compatible fetchAll
    public function fetchAll($sql, $params = []) {
        $stmt = $this->query($sql, $params);
        
        // Check if it's a mysqli_stmt or mysqli_result
        if ($stmt instanceof \mysqli_stmt) {
            $stmt->execute();
            $result = $stmt->get_result();
            if ($result) {
                return $result->fetch_all(MYSQLI_ASSOC);
            }
            return [];
        } elseif ($stmt instanceof \mysqli_result) {
            return $stmt->fetch_all(MYSQLI_ASSOC);
        }
        
        return [];
    }
    
    // FIXED: mysqlnd compatible fetchOne
    public function fetchOne($sql, $params = []) {
        $stmt = $this->query($sql, $params);
        
        if ($stmt instanceof \mysqli_stmt) {
            $stmt->execute();
            $result = $stmt->get_result();
            if ($result) {
                return $result->fetch_assoc();
            }
        } elseif ($stmt instanceof \mysqli_result) {
            return $stmt->fetch_assoc();
        }
        
        return null;
    }
    
    public function insert($table, $data) {
        $columns = implode(', ', array_keys($data));
        $placeholders = implode(', ', array_fill(0, count($data), '?'));
        
        $sql = "INSERT INTO {$table} ({$columns}) VALUES ({$placeholders})";
        $this->query($sql, array_values($data));
        
        return $this->connection->insert_id;
    }
    
    public function update($table, $data, $where, $whereParams = []) {
        $set = [];
        $values = [];
        
        foreach ($data as $column => $value) {
            $set[] = "{$column} = ?";
            $values[] = $value;
        }
        
        $setClause = implode(', ', $set);
        $sql = "UPDATE {$table} SET {$setClause} WHERE {$where}";
        
        $params = array_merge($values, $whereParams);
        $this->query($sql, $params);
        
        return $this->connection->affected_rows;
    }
    
    public function escape($value) {
        return $this->connection->real_escape_string($value);
    }
    
    public function beginTransaction() {
        return $this->connection->begin_transaction();
    }
    
    public function commit() {
        return $this->connection->commit();
    }
    
    public function rollback() {
        return $this->connection->rollback();
    }
    
    public function getError() {
        return $this->error;
    }
    
    public function getConnection() {
        return $this->connection;
    }
    
    // Helper method for backward compatibility
    public function getResult($stmt) {
        if (method_exists($stmt, 'get_result')) {
            return $stmt->get_result();
        } else {
            // For mysqlnd without get_result
            $stmt->store_result();
            $variables = [];
            $data = [];
            $meta = $stmt->result_metadata();
            
            if ($meta) {
                while ($field = $meta->fetch_field()) {
                    $variables[] = &$data[$field->name];
                }
                
                call_user_func_array([$stmt, 'bind_result'], $variables);
                
                $result = [];
                while ($stmt->fetch()) {
                    $row = [];
                    foreach ($data as $k => $v) {
                        $row[$k] = $v;
                    }
                    $result[] = $row;
                }
                return (object)['fetch_all' => function() use ($result) { return $result; }];
            }
        }
        return null;
    }
}
