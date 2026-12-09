-- EcoQuiz AI Phase 17 account and persistence schema.
-- Target: MySQL 8.0+. Back up the target database before applying.
SET NAMES utf8mb4;

CREATE TABLE user_accounts (
	id VARCHAR(36) NOT NULL, 
	email VARCHAR(254) NOT NULL, 
	display_name VARCHAR(100) NOT NULL, 
	`role` VARCHAR(20) NOT NULL, 
	password_hash VARCHAR(255) NOT NULL, 
	is_active BOOL NOT NULL, 
	email_verified_at DATETIME, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id)
);

CREATE UNIQUE INDEX ix_user_accounts_email ON user_accounts (email);

CREATE INDEX ix_user_accounts_role ON user_accounts (`role`);

CREATE TABLE educator_classrooms (
	id VARCHAR(36) NOT NULL, 
	educator_user_id VARCHAR(36) NOT NULL, 
	class_name VARCHAR(100) NOT NULL, 
	school_name VARCHAR(180) NOT NULL, 
	invite_code_hash VARCHAR(64) NOT NULL, 
	invite_code_hint VARCHAR(8) NOT NULL, 
	is_active BOOL NOT NULL, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(educator_user_id) REFERENCES user_accounts (id) ON DELETE CASCADE
);

CREATE INDEX ix_educator_classrooms_educator_user_id ON educator_classrooms (educator_user_id);

CREATE UNIQUE INDEX ix_educator_classrooms_invite_code_hash ON educator_classrooms (invite_code_hash);

CREATE TABLE student_profiles (
	id VARCHAR(36) NOT NULL, 
	parent_user_id VARCHAR(36) NOT NULL, 
	display_name VARCHAR(80) NOT NULL, 
	education_system VARCHAR(20) NOT NULL, 
	profile_data JSON NOT NULL, 
	consent_status VARCHAR(40) NOT NULL, 
	consent_method VARCHAR(50), 
	consent_granted_at DATETIME, 
	is_active BOOL NOT NULL, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(parent_user_id) REFERENCES user_accounts (id) ON DELETE CASCADE
);

CREATE INDEX ix_student_profiles_parent_user_id ON student_profiles (parent_user_id);

CREATE TABLE auth_sessions (
	id VARCHAR(36) NOT NULL, 
	user_id VARCHAR(36) NOT NULL, 
	token_hash VARCHAR(64) NOT NULL, 
	active_student_profile_id VARCHAR(36), 
	expires_at DATETIME NOT NULL, 
	revoked_at DATETIME, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES user_accounts (id) ON DELETE CASCADE, 
	FOREIGN KEY(active_student_profile_id) REFERENCES student_profiles (id) ON DELETE SET NULL
);

CREATE UNIQUE INDEX ix_auth_sessions_token_hash ON auth_sessions (token_hash);

CREATE INDEX ix_auth_sessions_expires_at ON auth_sessions (expires_at);

CREATE INDEX ix_auth_sessions_user_id ON auth_sessions (user_id);

CREATE TABLE consent_audit (
	id VARCHAR(36) NOT NULL, 
	student_profile_id VARCHAR(36) NOT NULL, 
	actor_user_id VARCHAR(36) NOT NULL, 
	action VARCHAR(50) NOT NULL, 
	details JSON NOT NULL, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(student_profile_id) REFERENCES student_profiles (id) ON DELETE CASCADE, 
	FOREIGN KEY(actor_user_id) REFERENCES user_accounts (id) ON DELETE CASCADE
);

CREATE INDEX ix_consent_audit_actor_user_id ON consent_audit (actor_user_id);

CREATE INDEX ix_consent_audit_student_profile_id ON consent_audit (student_profile_id);

CREATE TABLE educator_student_access (
	id VARCHAR(36) NOT NULL, 
	classroom_id VARCHAR(36) NOT NULL, 
	educator_user_id VARCHAR(36) NOT NULL, 
	student_profile_id VARCHAR(36) NOT NULL, 
	granted_by_parent_user_id VARCHAR(36) NOT NULL, 
	consent_scope VARCHAR(60) NOT NULL, 
	granted_at DATETIME NOT NULL, 
	revoked_at DATETIME, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_classroom_student UNIQUE (classroom_id, student_profile_id), 
	FOREIGN KEY(classroom_id) REFERENCES educator_classrooms (id) ON DELETE CASCADE, 
	FOREIGN KEY(educator_user_id) REFERENCES user_accounts (id) ON DELETE CASCADE, 
	FOREIGN KEY(student_profile_id) REFERENCES student_profiles (id) ON DELETE CASCADE, 
	FOREIGN KEY(granted_by_parent_user_id) REFERENCES user_accounts (id) ON DELETE CASCADE
);

CREATE INDEX ix_educator_student_access_student_profile_id ON educator_student_access (student_profile_id);

CREATE INDEX ix_educator_student_access_educator_user_id ON educator_student_access (educator_user_id);

CREATE INDEX ix_educator_student_access_classroom_id ON educator_student_access (classroom_id);

CREATE TABLE quiz_attempts (
	id VARCHAR(36) NOT NULL, 
	quiz_id VARCHAR(80) NOT NULL, 
	student_profile_id VARCHAR(36) NOT NULL, 
	score INTEGER NOT NULL, 
	total INTEGER NOT NULL, 
	accuracy FLOAT NOT NULL, 
	topic VARCHAR(160) NOT NULL, 
	education_system VARCHAR(20) NOT NULL, 
	result_data JSON NOT NULL, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(student_profile_id) REFERENCES student_profiles (id) ON DELETE CASCADE
);

CREATE INDEX ix_quiz_attempts_student_profile_id ON quiz_attempts (student_profile_id);

CREATE INDEX ix_quiz_attempts_created_at ON quiz_attempts (created_at);

CREATE UNIQUE INDEX ix_quiz_attempts_quiz_id ON quiz_attempts (quiz_id);
