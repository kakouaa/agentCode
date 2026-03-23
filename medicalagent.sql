-- ============================================================
-- 医疗诊断多智能体协作平台数据库初始化脚本
-- 数据库: MySQL 8.0+
-- 说明:
-- 1. 使用 InnoDB 引擎与 utf8mb4 字符集
-- 2. 为避免与系统保留字冲突，用户表命名为 sys_user
-- 3. 包含用户、会话、问诊记录、诊断结果、结构化病历、知识文档、知识切片、智能体日志等核心表
-- ============================================================

SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;

CREATE DATABASE IF NOT EXISTS medical_multi_agent_platform
DEFAULT CHARACTER SET utf8mb4
DEFAULT COLLATE utf8mb4_unicode_ci;

USE medical_multi_agent_platform;

-- ============================================================
-- 1. 用户表
-- ============================================================
DROP TABLE IF EXISTS sys_user;
CREATE TABLE sys_user (
    id BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '用户主键',
    username VARCHAR(50) NOT NULL UNIQUE COMMENT '用户名',
    password_hash VARCHAR(255) NOT NULL COMMENT '加密密码',
    real_name VARCHAR(50) DEFAULT NULL COMMENT '真实姓名',
    gender TINYINT DEFAULT 0 COMMENT '性别：0未知，1男，2女',
    age INT DEFAULT NULL COMMENT '年龄',
    phone VARCHAR(20) DEFAULT NULL COMMENT '手机号',
    email VARCHAR(100) DEFAULT NULL COMMENT '邮箱',
    role VARCHAR(20) NOT NULL DEFAULT 'patient' COMMENT '角色：patient/admin',
    avatar_url VARCHAR(255) DEFAULT NULL COMMENT '头像地址',
    status TINYINT NOT NULL DEFAULT 1 COMMENT '状态：1正常，0禁用',
    last_login_time DATETIME DEFAULT NULL COMMENT '最后登录时间',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    INDEX idx_user_username (username),
    INDEX idx_user_role (role),
    INDEX idx_user_status (status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='用户表';

-- ============================================================
-- 2. Access Token 表
-- ============================================================
DROP TABLE IF EXISTS user_access_token;
CREATE TABLE user_access_token (
    id BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT 'Token 记录主键',
    user_id BIGINT NOT NULL COMMENT '用户ID',
    jti VARCHAR(64) NOT NULL UNIQUE COMMENT 'JWT 唯一标识',
    token_type VARCHAR(20) NOT NULL DEFAULT 'access' COMMENT 'Token 类型',
    expires_at DATETIME NOT NULL COMMENT 'Token 过期时间',
    revoked_at DATETIME DEFAULT NULL COMMENT 'Token 注销时间',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    CONSTRAINT fk_token_user FOREIGN KEY (user_id) REFERENCES sys_user(id),
    INDEX idx_token_user_id (user_id),
    INDEX idx_token_jti (jti),
    INDEX idx_token_expires_at (expires_at),
    INDEX idx_token_revoked_at (revoked_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='用户 Access Token 表';

-- ============================================================
-- 3. 会话记录表
-- ============================================================
DROP TABLE IF EXISTS conversation_session;
CREATE TABLE conversation_session (
    id BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '会话主键',
    session_no VARCHAR(64) NOT NULL UNIQUE COMMENT '会话编号',
    user_id BIGINT NOT NULL COMMENT '用户ID',
    title VARCHAR(200) DEFAULT NULL COMMENT '会话标题',
    chief_complaint VARCHAR(500) DEFAULT NULL COMMENT '主诉摘要',
    session_status VARCHAR(20) NOT NULL DEFAULT 'ongoing' COMMENT '会话状态：ongoing/completed/cancelled',
    current_agent VARCHAR(50) DEFAULT NULL COMMENT '当前处理智能体',
    context_summary TEXT DEFAULT NULL COMMENT '会话上下文摘要',
    start_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '开始时间',
    end_time DATETIME DEFAULT NULL COMMENT '结束时间',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    CONSTRAINT fk_session_user FOREIGN KEY (user_id) REFERENCES sys_user(id),
    INDEX idx_session_user_id (user_id),
    INDEX idx_session_status (session_status),
    INDEX idx_session_start_time (start_time)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='会话记录表';

-- ============================================================
-- 4. 问诊记录表
-- ============================================================
DROP TABLE IF EXISTS consultation_record;
CREATE TABLE consultation_record (
    id BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '问诊记录主键',
    session_id BIGINT NOT NULL COMMENT '会话ID',
    round_no INT NOT NULL COMMENT '对话轮次',
    speaker_type VARCHAR(20) NOT NULL COMMENT '发言方类型：user/agent/system',
    speaker_name VARCHAR(50) DEFAULT NULL COMMENT '发言方名称',
    input_text TEXT DEFAULT NULL COMMENT '输入内容',
    output_text TEXT DEFAULT NULL COMMENT '输出内容',
    structured_data JSON DEFAULT NULL COMMENT '阶段性结构化数据',
    intent_type VARCHAR(50) DEFAULT NULL COMMENT '意图类型',
    message_status VARCHAR(20) NOT NULL DEFAULT 'success' COMMENT '消息状态：success/failed/reviewed',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    CONSTRAINT fk_consultation_session FOREIGN KEY (session_id) REFERENCES conversation_session(id),
    UNIQUE KEY uk_session_round_speaker (session_id, round_no, speaker_type, speaker_name),
    INDEX idx_consultation_session_id (session_id),
    INDEX idx_consultation_round_no (round_no),
    INDEX idx_consultation_speaker_type (speaker_type)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='问诊记录表';

-- ============================================================
-- 5. 诊断结果表
-- ============================================================
DROP TABLE IF EXISTS diagnosis_result;
CREATE TABLE diagnosis_result (
    id BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '诊断结果主键',
    session_id BIGINT NOT NULL COMMENT '会话ID',
    triage_summary TEXT DEFAULT NULL COMMENT '分诊摘要',
    preliminary_diagnosis TEXT DEFAULT NULL COMMENT '初步诊断',
    possible_diseases JSON DEFAULT NULL COMMENT '候选疾病列表',
    diagnosis_basis TEXT DEFAULT NULL COMMENT '诊断依据',
    risk_level VARCHAR(20) DEFAULT NULL COMMENT '风险等级：low/medium/high/emergency',
    review_comments TEXT DEFAULT NULL COMMENT '审核意见',
    final_advice TEXT DEFAULT NULL COMMENT '最终建议',
    markdown_report LONGTEXT DEFAULT NULL COMMENT 'Markdown报告',
    structured_report JSON DEFAULT NULL COMMENT '结构化诊断报告',
    reviewed_flag TINYINT NOT NULL DEFAULT 0 COMMENT '是否已审核',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    CONSTRAINT fk_diagnosis_session FOREIGN KEY (session_id) REFERENCES conversation_session(id),
    INDEX idx_diagnosis_session_id (session_id),
    INDEX idx_diagnosis_risk_level (risk_level),
    INDEX idx_diagnosis_reviewed_flag (reviewed_flag)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='诊断结果表';

-- ============================================================
-- 6. 患者结构化病历表
-- ============================================================
DROP TABLE IF EXISTS structured_medical_record;
CREATE TABLE structured_medical_record (
    id BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '结构化病历主键',
    session_id BIGINT NOT NULL COMMENT '会话ID',
    user_id BIGINT NOT NULL COMMENT '用户ID',
    chief_complaint VARCHAR(500) DEFAULT NULL COMMENT '主诉',
    present_illness TEXT DEFAULT NULL COMMENT '现病史',
    past_history TEXT DEFAULT NULL COMMENT '既往史',
    allergy_history TEXT DEFAULT NULL COMMENT '过敏史',
    medication_history TEXT DEFAULT NULL COMMENT '用药史',
    family_history TEXT DEFAULT NULL COMMENT '家族史',
    personal_history TEXT DEFAULT NULL COMMENT '个人史',
    marital_history VARCHAR(100) DEFAULT NULL COMMENT '婚育史',
    menstrual_history VARCHAR(255) DEFAULT NULL COMMENT '月经史',
    physical_signs TEXT DEFAULT NULL COMMENT '体征信息',
    symptom_summary TEXT DEFAULT NULL COMMENT '症状总结',
    structured_json JSON NOT NULL COMMENT '完整结构化病历JSON',
    data_source VARCHAR(50) DEFAULT NULL COMMENT '数据来源：triage_agent/report_agent',
    record_status VARCHAR(20) NOT NULL DEFAULT 'final' COMMENT '状态：draft/final',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    CONSTRAINT fk_record_session FOREIGN KEY (session_id) REFERENCES conversation_session(id),
    CONSTRAINT fk_record_user FOREIGN KEY (user_id) REFERENCES sys_user(id),
    INDEX idx_record_session_id (session_id),
    INDEX idx_record_user_id (user_id),
    INDEX idx_record_status (record_status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='患者结构化病历表';

-- ============================================================
-- 7. 审核结果表
-- ============================================================
DROP TABLE IF EXISTS review_result;
CREATE TABLE review_result (
    id BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '审核结果主键',
    session_id BIGINT NOT NULL COMMENT '会话ID',
    risk_level VARCHAR(20) DEFAULT NULL COMMENT '风险等级：low/medium/high/emergency',
    logic_consistency VARCHAR(20) DEFAULT NULL COMMENT '逻辑一致性：pass/warn/fail',
    safety_flags JSON DEFAULT NULL COMMENT '安全告警列表',
    hallucination_flags JSON DEFAULT NULL COMMENT '幻觉告警列表',
    review_comments TEXT DEFAULT NULL COMMENT '审核意见',
    revised_advice TEXT DEFAULT NULL COMMENT '修订建议',
    structured_payload JSON DEFAULT NULL COMMENT '完整结构化审核载荷',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    CONSTRAINT fk_review_result_session FOREIGN KEY (session_id) REFERENCES conversation_session(id),
    INDEX idx_review_result_session_id (session_id),
    INDEX idx_review_result_risk_level (risk_level)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='审核结果表';

-- ============================================================
-- 8. 报告结果表
-- ============================================================
DROP TABLE IF EXISTS report_result;
CREATE TABLE report_result (
    id BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '报告结果主键',
    session_id BIGINT NOT NULL COMMENT '会话ID',
    summary TEXT DEFAULT NULL COMMENT '报告摘要',
    key_findings JSON DEFAULT NULL COMMENT '关键发现',
    risk_alerts JSON DEFAULT NULL COMMENT '风险告警',
    recommended_plan JSON DEFAULT NULL COMMENT '建议方案',
    follow_up TEXT DEFAULT NULL COMMENT '随访建议',
    markdown_report LONGTEXT DEFAULT NULL COMMENT 'Markdown报告',
    structured_record JSON DEFAULT NULL COMMENT '结构化病历内容',
    structured_payload JSON DEFAULT NULL COMMENT '完整结构化报告载荷',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    CONSTRAINT fk_report_result_session FOREIGN KEY (session_id) REFERENCES conversation_session(id),
    INDEX idx_report_result_session_id (session_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='报告结果表';

-- ============================================================
-- 9. 知识库文档表
-- ============================================================
DROP TABLE IF EXISTS knowledge_document;
CREATE TABLE knowledge_document (
    id BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '文档主键',
    doc_no VARCHAR(64) NOT NULL UNIQUE COMMENT '文档编号',
    title VARCHAR(255) NOT NULL COMMENT '文档标题',
    doc_type VARCHAR(50) NOT NULL COMMENT '文档类型：guide/drug/manual/case',
    source_name VARCHAR(255) DEFAULT NULL COMMENT '来源名称',
    source_url VARCHAR(500) DEFAULT NULL COMMENT '来源链接',
    author_org VARCHAR(255) DEFAULT NULL COMMENT '发布机构',
    content_text LONGTEXT DEFAULT NULL COMMENT '原始文本内容',
    summary TEXT DEFAULT NULL COMMENT '文档摘要',
    version VARCHAR(50) DEFAULT NULL COMMENT '版本号',
    effective_date DATE DEFAULT NULL COMMENT '生效日期',
    vector_status VARCHAR(20) NOT NULL DEFAULT 'pending' COMMENT '向量化状态：pending/completed/failed',
    chunk_count INT NOT NULL DEFAULT 0 COMMENT '切片数量',
    is_active TINYINT NOT NULL DEFAULT 1 COMMENT '是否启用',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    INDEX idx_doc_type (doc_type),
    INDEX idx_vector_status (vector_status),
    INDEX idx_is_active (is_active)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='知识库文档表';

-- ============================================================
-- 10. 知识切片表
-- ============================================================
DROP TABLE IF EXISTS knowledge_chunk;
CREATE TABLE knowledge_chunk (
    id BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '切片主键',
    document_id BIGINT NOT NULL COMMENT '所属文档ID',
    chunk_no INT NOT NULL COMMENT '切片序号',
    chunk_text TEXT NOT NULL COMMENT '切片文本',
    keywords VARCHAR(500) DEFAULT NULL COMMENT '关键词',
    vector_id VARCHAR(100) DEFAULT NULL COMMENT '向量数据库中的ID',
    token_count INT DEFAULT NULL COMMENT 'Token数量',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    CONSTRAINT fk_chunk_document FOREIGN KEY (document_id) REFERENCES knowledge_document(id),
    UNIQUE KEY uk_document_chunk_no (document_id, chunk_no),
    INDEX idx_chunk_document_id (document_id),
    INDEX idx_chunk_vector_id (vector_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='知识切片表';

-- ============================================================
-- 11. 智能体执行日志表
-- ============================================================
DROP TABLE IF EXISTS agent_execution_log;
CREATE TABLE agent_execution_log (
    id BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '日志主键',
    session_id BIGINT NOT NULL COMMENT '会话ID',
    agent_name VARCHAR(50) NOT NULL COMMENT '智能体名称',
    input_payload JSON DEFAULT NULL COMMENT '输入参数',
    output_payload JSON DEFAULT NULL COMMENT '输出结果',
    execution_status VARCHAR(20) NOT NULL DEFAULT 'success' COMMENT '执行状态：success/failed/running',
    duration_ms INT DEFAULT NULL COMMENT '执行耗时(毫秒)',
    error_message TEXT DEFAULT NULL COMMENT '错误信息',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    CONSTRAINT fk_agentlog_session FOREIGN KEY (session_id) REFERENCES conversation_session(id),
    INDEX idx_agentlog_session_id (session_id),
    INDEX idx_agentlog_agent_name (agent_name),
    INDEX idx_agentlog_status (execution_status),
    INDEX idx_agentlog_created_at (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='智能体执行日志表';

SET FOREIGN_KEY_CHECKS = 1;

-- ============================================================
-- 可选：初始化示例管理员账号（如不需要可删除）
-- 密码字段请替换为真实加密值
-- ============================================================
-- INSERT INTO sys_user (username, password_hash, real_name, role)
-- VALUES ('admin', 'your_password_hash_here', '系统管理员', 'admin');
