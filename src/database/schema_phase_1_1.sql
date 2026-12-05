-- EcoQuiz AI — Phase 1.1 academic foundation
-- Target: MySQL 8.0+
-- This is the academic hierarchy only. Assessment/authentication tables follow in later phases.
-- Do not seed syllabus subjects/chapters until verified official sources are selected.

CREATE DATABASE IF NOT EXISTS ecoquiz_ai
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_0900_ai_ci;

USE ecoquiz_ai;

CREATE TABLE academic_boards (
    board_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    board_code VARCHAR(40) NOT NULL UNIQUE,
    board_name VARCHAR(180) NOT NULL,
    board_type ENUM('SCHOOL_BOARD', 'PRE_UNIVERSITY_AUTHORITY', 'OTHER') NOT NULL,
    state_code CHAR(2) NULL,
    country_code CHAR(2) NOT NULL DEFAULT 'IN',
    official_website VARCHAR(500) NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CHECK (state_code IS NULL OR state_code REGEXP '^[A-Z]{2}$')
) ENGINE=InnoDB;

CREATE TABLE institutions (
    institution_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    institution_code VARCHAR(60) NOT NULL UNIQUE,
    institution_name VARCHAR(220) NOT NULL,
    institution_type ENUM('UNIVERSITY', 'AUTONOMOUS_COLLEGE', 'AFFILIATED_COLLEGE', 'OTHER') NOT NULL,
    state_code CHAR(2) NULL,
    website_url VARCHAR(500) NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE academic_programs (
    program_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    program_code VARCHAR(60) NOT NULL UNIQUE,
    program_name VARCHAR(180) NOT NULL,
    program_type ENUM('SCHOOL', 'PRE_UNIVERSITY', 'UNDERGRADUATE', 'POSTGRADUATE', 'OTHER') NOT NULL,
    qualification_code VARCHAR(40) NULL,
    degree_name VARCHAR(120) NULL,
    branch_name VARCHAR(180) NULL,
    institution_id BIGINT UNSIGNED NULL,
    description TEXT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_program_institution
      FOREIGN KEY (institution_id) REFERENCES institutions(institution_id)
      ON UPDATE CASCADE ON DELETE RESTRICT,
    INDEX idx_program_type (program_type),
    INDEX idx_program_branch (branch_name)
) ENGINE=InnoDB;

CREATE TABLE curriculum_versions (
    curriculum_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    curriculum_code VARCHAR(80) NOT NULL UNIQUE,
    curriculum_name VARCHAR(220) NOT NULL,
    board_id BIGINT UNSIGNED NULL,
    institution_id BIGINT UNSIGNED NULL,
    scheme_code VARCHAR(80) NULL,
    scheme_name VARCHAR(180) NULL,
    academic_year VARCHAR(20) NOT NULL,
    effective_from DATE NULL,
    effective_to DATE NULL,
    source_title VARCHAR(300) NULL,
    source_url VARCHAR(1000) NULL,
    source_retrieved_at DATETIME NULL,
    verification_status ENUM('DRAFT', 'NEEDS_REVIEW', 'VERIFIED', 'RETIRED') NOT NULL DEFAULT 'DRAFT',
    verified_by VARCHAR(120) NULL,
    verified_at DATETIME NULL,
    notes TEXT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_curriculum_board
      FOREIGN KEY (board_id) REFERENCES academic_boards(board_id)
      ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT fk_curriculum_institution
      FOREIGN KEY (institution_id) REFERENCES institutions(institution_id)
      ON UPDATE CASCADE ON DELETE RESTRICT,
    CHECK (effective_to IS NULL OR effective_from IS NULL OR effective_to >= effective_from),
    INDEX idx_curriculum_year (academic_year),
    INDEX idx_curriculum_status (verification_status)
) ENGINE=InnoDB;

CREATE TABLE program_curricula (
    program_curriculum_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    program_id BIGINT UNSIGNED NOT NULL,
    curriculum_id BIGINT UNSIGNED NOT NULL,
    is_default BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_program_curricula_program
      FOREIGN KEY (program_id) REFERENCES academic_programs(program_id)
      ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT fk_program_curricula_curriculum
      FOREIGN KEY (curriculum_id) REFERENCES curriculum_versions(curriculum_id)
      ON UPDATE CASCADE ON DELETE RESTRICT,
    UNIQUE KEY uq_program_curriculum (program_id, curriculum_id)
) ENGINE=InnoDB;

CREATE TABLE academic_levels (
    academic_level_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    program_id BIGINT UNSIGNED NOT NULL,
    level_type ENUM('CLASS', 'PUC_YEAR', 'SEMESTER', 'YEAR', 'OTHER') NOT NULL,
    level_number TINYINT UNSIGNED NOT NULL,
    level_label VARCHAR(80) NOT NULL,
    display_order SMALLINT UNSIGNED NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    CONSTRAINT fk_level_program
      FOREIGN KEY (program_id) REFERENCES academic_programs(program_id)
      ON UPDATE CASCADE ON DELETE RESTRICT,
    UNIQUE KEY uq_program_level (program_id, level_type, level_number),
    INDEX idx_level_order (program_id, display_order)
) ENGINE=InnoDB;

CREATE TABLE curriculum_subjects (
    curriculum_subject_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    program_curriculum_id BIGINT UNSIGNED NOT NULL,
    academic_level_id BIGINT UNSIGNED NOT NULL,
    subject_code VARCHAR(80) NULL,
    subject_name VARCHAR(180) NOT NULL,
    subject_category VARCHAR(100) NULL,
    language_code VARCHAR(12) NOT NULL DEFAULT 'en',
    source_page_reference VARCHAR(180) NULL,
    verification_status ENUM('DRAFT', 'NEEDS_REVIEW', 'VERIFIED', 'RETIRED') NOT NULL DEFAULT 'DRAFT',
    display_order SMALLINT UNSIGNED NOT NULL DEFAULT 0,
    CONSTRAINT fk_subject_program_curriculum
      FOREIGN KEY (program_curriculum_id) REFERENCES program_curricula(program_curriculum_id)
      ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT fk_subject_level
      FOREIGN KEY (academic_level_id) REFERENCES academic_levels(academic_level_id)
      ON UPDATE CASCADE ON DELETE RESTRICT,
    INDEX idx_subject_curriculum_level (program_curriculum_id, academic_level_id),
    INDEX idx_subject_name (subject_name)
) ENGINE=InnoDB;

CREATE TABLE chapters_units (
    chapter_unit_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    curriculum_subject_id BIGINT UNSIGNED NOT NULL,
    parent_unit_id BIGINT UNSIGNED NULL,
    unit_type ENUM('CHAPTER', 'UNIT', 'MODULE', 'SECTION', 'OTHER') NOT NULL,
    unit_code VARCHAR(80) NULL,
    unit_title VARCHAR(240) NOT NULL,
    description TEXT NULL,
    display_order SMALLINT UNSIGNED NOT NULL DEFAULT 0,
    source_page_start INT UNSIGNED NULL,
    source_page_end INT UNSIGNED NULL,
    verification_status ENUM('DRAFT', 'NEEDS_REVIEW', 'VERIFIED', 'RETIRED') NOT NULL DEFAULT 'DRAFT',
    CONSTRAINT fk_unit_subject
      FOREIGN KEY (curriculum_subject_id) REFERENCES curriculum_subjects(curriculum_subject_id)
      ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT fk_unit_parent
      FOREIGN KEY (parent_unit_id) REFERENCES chapters_units(chapter_unit_id)
      ON UPDATE CASCADE ON DELETE RESTRICT,
    INDEX idx_unit_subject_order (curriculum_subject_id, display_order)
) ENGINE=InnoDB;

CREATE TABLE concepts (
    concept_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    chapter_unit_id BIGINT UNSIGNED NOT NULL,
    parent_concept_id BIGINT UNSIGNED NULL,
    concept_code VARCHAR(100) NULL,
    concept_name VARCHAR(240) NOT NULL,
    description TEXT NULL,
    difficulty_band ENUM('FOUNDATIONAL', 'INTERMEDIATE', 'ADVANCED') NULL,
    display_order SMALLINT UNSIGNED NOT NULL DEFAULT 0,
    verification_status ENUM('DRAFT', 'NEEDS_REVIEW', 'VERIFIED', 'RETIRED') NOT NULL DEFAULT 'DRAFT',
    CONSTRAINT fk_concept_unit
      FOREIGN KEY (chapter_unit_id) REFERENCES chapters_units(chapter_unit_id)
      ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT fk_concept_parent
      FOREIGN KEY (parent_concept_id) REFERENCES concepts(concept_id)
      ON UPDATE CASCADE ON DELETE RESTRICT,
    INDEX idx_concept_unit_order (chapter_unit_id, display_order),
    INDEX idx_concept_name (concept_name)
) ENGINE=InnoDB;

CREATE TABLE learning_outcomes (
    learning_outcome_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    concept_id BIGINT UNSIGNED NOT NULL,
    outcome_code VARCHAR(100) NULL,
    outcome_text TEXT NOT NULL,
    outcome_type ENUM('KNOWLEDGE', 'UNDERSTANDING', 'APPLICATION', 'ANALYSIS', 'OTHER') NOT NULL DEFAULT 'UNDERSTANDING',
    source_reference VARCHAR(300) NULL,
    verification_status ENUM('DRAFT', 'NEEDS_REVIEW', 'VERIFIED', 'RETIRED') NOT NULL DEFAULT 'DRAFT',
    CONSTRAINT fk_outcome_concept
      FOREIGN KEY (concept_id) REFERENCES concepts(concept_id)
      ON UPDATE CASCADE ON DELETE RESTRICT,
    INDEX idx_outcome_concept (concept_id)
) ENGINE=InnoDB;
