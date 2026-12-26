CREATE DATABASE IF NOT EXISTS projectmentor
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE projectmentor;

CREATE TABLE IF NOT EXISTS projects (
    id INT NOT NULL AUTO_INCREMENT,
    name VARCHAR(120) NOT NULL,
    description TEXT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS project_analyses (
    project_id INT NOT NULL,
    analysis_data JSON NOT NULL,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (project_id),
    CONSTRAINT fk_project_analyses_project
        FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS project_chunk_embeddings (
    id INT NOT NULL AUTO_INCREMENT,
    project_id INT NOT NULL,
    source_path TEXT NOT NULL,
    chunk_index INT NOT NULL,
    start_line INT NOT NULL,
    end_line INT NOT NULL,
    provider VARCHAR(64) NOT NULL,
    model VARCHAR(255) NOT NULL,
    dimension INT NOT NULL,
    vector JSON NOT NULL,
    PRIMARY KEY (id),
    INDEX ix_project_chunk_embeddings_project_id (project_id),
    CONSTRAINT fk_project_chunk_embeddings_project
        FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
) ENGINE=InnoDB;
