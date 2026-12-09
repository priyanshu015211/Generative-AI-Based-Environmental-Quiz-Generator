-- EcoQuiz AI Phase 18 account email-verification and password-recovery tokens.
-- Target: MySQL 8.0+. Back up the target database before applying.
SET NAMES utf8mb4;

CREATE TABLE account_action_tokens (
    id VARCHAR(36) NOT NULL,
    user_id VARCHAR(36) NOT NULL,
    purpose VARCHAR(30) NOT NULL,
    token_hash VARCHAR(64) NOT NULL,
    expires_at DATETIME NOT NULL,
    consumed_at DATETIME NULL,
    created_at DATETIME NOT NULL,
    PRIMARY KEY (id),
    CONSTRAINT fk_account_action_tokens_user
        FOREIGN KEY (user_id) REFERENCES user_accounts (id) ON DELETE CASCADE
);

CREATE UNIQUE INDEX ix_account_action_tokens_token_hash
    ON account_action_tokens (token_hash);
CREATE INDEX ix_account_action_tokens_user_id
    ON account_action_tokens (user_id);
CREATE INDEX ix_account_action_tokens_purpose
    ON account_action_tokens (purpose);
CREATE INDEX ix_account_action_tokens_expires_at
    ON account_action_tokens (expires_at);
