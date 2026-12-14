
-- 1. QUIZ QUESTIONS
CREATE TABLE quiz_questions (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    quiz_id BIGINT NOT NULL,
    question_text TEXT NOT NULL,
    marks DECIMAL(8,2) NOT NULL DEFAULT 1.00,
    sort_order INT NOT NULL DEFAULT 1,
    is_active TINYINT(1) NOT NULL DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (quiz_id)
        REFERENCES quizzes(id)
        ON DELETE CASCADE
);

-- 2. QUIZ OPTIONS
CREATE TABLE quiz_options (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    question_id BIGINT NOT NULL,
    option_text TEXT NOT NULL,
    is_correct TINYINT(1) NOT NULL DEFAULT 0,

    FOREIGN KEY (question_id)
        REFERENCES quiz_questions(id)
        ON DELETE CASCADE
);

-- 3. QUIZ SUBMISSIONS
CREATE TABLE quiz_submissions (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    quiz_id BIGINT NOT NULL,
    student_id BIGINT NOT NULL,
    attempt_number INT NOT NULL DEFAULT 1,
    score DECIMAL(8,2) NOT NULL DEFAULT 0,
    total_marks DECIMAL(8,2) NOT NULL,
    is_passed TINYINT(1) NOT NULL DEFAULT 0,
    started_at DATETIME NOT NULL,
    submitted_at DATETIME NOT NULL,

    FOREIGN KEY (quiz_id)
        REFERENCES quizzes(id),

    FOREIGN KEY (student_id)
        REFERENCES users(id)
);

-- 4. QUIZ SUBMISSION ANSWERS
CREATE TABLE quiz_submission_answers (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    submission_id BIGINT NOT NULL,
    question_id BIGINT NOT NULL,
    selected_option_id BIGINT NOT NULL,
    is_correct TINYINT(1) NOT NULL DEFAULT 0,
    marks_awarded DECIMAL(8,2) NOT NULL DEFAULT 0,

    FOREIGN KEY (submission_id)
        REFERENCES quiz_submissions(id)
        ON DELETE CASCADE,

    FOREIGN KEY (question_id)
        REFERENCES quiz_questions(id),

    FOREIGN KEY (selected_option_id)
        REFERENCES quiz_options(id),

    UNIQUE KEY unique_submission_question
        (submission_id, question_id)
);
