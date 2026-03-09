CREATE TABLE IF NOT EXISTS vagas (
    id INT NOT NULL AUTO_INCREMENT,
    titulo VARCHAR(255) NOT NULL,
    empresa VARCHAR(255) NOT NULL,
    localizacao VARCHAR(255),
    link VARCHAR(500) NOT NULL UNIQUE,
    descricao TEXT,
    plataforma ENUM('LinkedIn', 'Gupy') NOT NULL,
    status ENUM('pendente', 'aplicado', 'ignorado') NOT NULL DEFAULT 'pendente',
    data_criacao TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
