-- EcoQuiz AI — Phase 1.2 curriculum catalogue support
-- Target: MySQL 8.0+
-- Run only after src/database/schema_phase_1_1.sql has been applied.
-- This migration has NOT been executed against a live database as part of this release.

USE ecoquiz_ai;

ALTER TABLE curriculum_subjects
    ADD COLUMN pathway_code VARCHAR(20) NOT NULL DEFAULT 'COMMON' AFTER academic_level_id,
    ADD COLUMN slot_identifier VARCHAR(100) NULL AFTER subject_code,
    ADD COLUMN is_selection_slot BOOLEAN NOT NULL DEFAULT FALSE AFTER subject_category,
    ADD COLUMN elective_group_code VARCHAR(80) NULL AFTER is_selection_slot,
    ADD COLUMN selection_rule ENUM('SELECT_ONE', 'SELECT_MULTIPLE') NULL AFTER elective_group_code,
    ADD COLUMN assessment_duration_hours DECIMAL(4,1) NULL AFTER selection_rule,
    ADD COLUMN cie_marks DECIMAL(6,2) NULL AFTER assessment_duration_hours,
    ADD COLUMN see_marks DECIMAL(6,2) NULL AFTER cie_marks,
    ADD COLUMN total_marks DECIMAL(6,2) NULL AFTER see_marks,
    ADD COLUMN credit_points DECIMAL(5,2) NULL AFTER total_marks,
    ADD COLUMN credit_label VARCHAR(12) NULL AFTER credit_points,
    ADD COLUMN source_pdf_page SMALLINT UNSIGNED NULL AFTER source_page_reference,
    ADD UNIQUE KEY uq_curriculum_subject_slot (
        program_curriculum_id,
        academic_level_id,
        pathway_code,
        slot_identifier
    ),
    ADD INDEX idx_curriculum_subject_pathway (
        program_curriculum_id,
        academic_level_id,
        pathway_code
    );

-- A selection slot (for example, a professional elective) is stored in
-- curriculum_subjects. Its selectable course alternatives are stored here.
-- A slot with an empty options list in the source catalogue has no rows here;
-- this is intentional when VTU points to a separate NPTEL/VTU course catalogue.
CREATE TABLE curriculum_subject_options (
    curriculum_subject_option_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    curriculum_subject_id BIGINT UNSIGNED NOT NULL,
    option_code VARCHAR(80) NOT NULL,
    option_name VARCHAR(180) NOT NULL,
    source_page_reference VARCHAR(180) NULL,
    source_pdf_page SMALLINT UNSIGNED NULL,
    verification_status ENUM('DRAFT', 'NEEDS_REVIEW', 'VERIFIED', 'RETIRED') NOT NULL DEFAULT 'DRAFT',
    display_order SMALLINT UNSIGNED NOT NULL DEFAULT 0,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_subject_option_subject
      FOREIGN KEY (curriculum_subject_id) REFERENCES curriculum_subjects(curriculum_subject_id)
      ON UPDATE CASCADE ON DELETE RESTRICT,
    UNIQUE KEY uq_subject_option_code (curriculum_subject_id, option_code),
    INDEX idx_subject_option_order (curriculum_subject_id, display_order)
) ENGINE=InnoDB;

-- Importer requirement:
-- Populate slot_identifier for every imported course row. Use the source course
-- code when present; for a source row without a code (such as the NCMC row),
-- use a stable local identifier such as 'SEM3-NCMC'. Do not invent a VTU code.
