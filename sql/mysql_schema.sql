CREATE TABLE tenants (
    id VARCHAR(36) PRIMARY KEY,
    name VARCHAR(128) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE users (
    id VARCHAR(36) PRIMARY KEY,
    tenant_id VARCHAR(36) NOT NULL,
    external_id VARCHAR(128) NOT NULL,
    display_name VARCHAR(128) NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_user_tenant_external (tenant_id, external_id),
    INDEX idx_user_tenant (tenant_id)
);

CREATE TABLE tasks (
    id VARCHAR(36) PRIMARY KEY,
    tenant_id VARCHAR(36) NOT NULL,
    user_id VARCHAR(36) NOT NULL,
    title VARCHAR(255) NOT NULL,
    status VARCHAR(32) NOT NULL DEFAULT 'active',
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_task_scope (tenant_id, user_id)
);

CREATE TABLE memory_events (
    id VARCHAR(36) PRIMARY KEY,
    tenant_id VARCHAR(36) NOT NULL,
    user_id VARCHAR(36) NOT NULL,
    task_id VARCHAR(36) NULL,
    layer ENUM('global', 'task') NOT NULL,
    raw_text TEXT NOT NULL,
    summary VARCHAR(512) NOT NULL,
    memory_type ENUM('preference', 'fact', 'event', 'intent', 'trait') NOT NULL,
    confidence DOUBLE NOT NULL,
    importance_score DOUBLE NOT NULL,
    frequency INT NOT NULL DEFAULT 1,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    last_seen_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_mem_event_scope (tenant_id, user_id, task_id, layer),
    INDEX idx_mem_event_recency (last_seen_at)
);

CREATE TABLE memory_patterns (
    id VARCHAR(36) PRIMARY KEY,
    tenant_id VARCHAR(36) NOT NULL,
    user_id VARCHAR(36) NOT NULL,
    task_id VARCHAR(36) NULL,
    layer ENUM('global', 'task') NOT NULL,
    summary VARCHAR(512) NOT NULL,
    memory_type ENUM('preference', 'fact', 'event', 'intent', 'trait') NOT NULL,
    source_event_count INT NOT NULL,
    confidence DOUBLE NOT NULL,
    importance_score DOUBLE NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    last_seen_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_mem_pattern_scope (tenant_id, user_id, task_id, layer),
    INDEX idx_mem_pattern_recency (last_seen_at)
);

CREATE TABLE memory_profiles (
    id VARCHAR(36) PRIMARY KEY,
    tenant_id VARCHAR(36) NOT NULL,
    user_id VARCHAR(36) NOT NULL,
    layer ENUM('global', 'task') NOT NULL DEFAULT 'global',
    trait_key VARCHAR(128) NOT NULL,
    summary VARCHAR(512) NOT NULL,
    confidence DOUBLE NOT NULL,
    strength DOUBLE NOT NULL,
    importance_score DOUBLE NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    last_seen_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uq_profile_trait (tenant_id, user_id, trait_key),
    INDEX idx_mem_profile_scope (tenant_id, user_id, layer)
);

