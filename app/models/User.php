<?php
/**
 * User Model
 */

class User
{
    private $db;
    
    public function __construct()
    {
        $this->db = Database::getInstance();
    }
    
    public function getAll()
    {
        $stmt = $this->db->query("SELECT * FROM users WHERE status = 'active'");
        return $stmt->fetchAll();
    }
    
    public function findById($id)
    {
        $stmt = $this->db->prepare("SELECT * FROM users WHERE id = ?");
        $stmt->execute([$id]);
        return $stmt->fetch();
    }
    
    public function create($data)
    {
        $stmt = $this->db->prepare("
            INSERT INTO users (username, email, password, role, created_at) 
            VALUES (?, ?, ?, ?, NOW())
        ");
        return $stmt->execute([
            $data['username'],
            $data['email'],
            password_hash($data['password'], PASSWORD_DEFAULT),
            $data['role'] ?? 'user'
        ]);
    }
}
