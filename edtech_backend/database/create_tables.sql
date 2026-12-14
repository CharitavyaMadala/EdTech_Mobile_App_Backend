# USERS TABLE #

CREATE TABLE users (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(255) NOT NULL UNIQUE,
    mobile_number VARCHAR(20) UNIQUE,
    password VARCHAR(255) NOT NULL,
    full_name VARCHAR(150) NOT NULL,
    photo_url TEXT,
    role ENUM('student', 'instructor', 'admin')
        NOT NULL DEFAULT 'student',
    is_verified BOOLEAN NOT NULL DEFAULT FALSE,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP
);

# CATEGORIES TABLE #

CREATE TABLE categories (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    slug VARCHAR(120) NOT NULL UNIQUE,
    icon VARCHAR(255),
    parent_id BIGINT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,

    CONSTRAINT fk_categories_parent
        FOREIGN KEY (parent_id)
        REFERENCES categories(id)
        ON DELETE SET NULL
);

# COURSES TABLE #

CREATE TABLE courses (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    instructor_id BIGINT NOT NULL,
    category_id BIGINT NOT NULL,
    title VARCHAR(200) NOT NULL,
    slug VARCHAR(220) NOT NULL UNIQUE,
    description TEXT,
    thumbnail_url TEXT,
    level ENUM('beginner', 'intermediate', 'advanced')
        NOT NULL DEFAULT 'beginner',
    is_free BOOLEAN NOT NULL DEFAULT TRUE,
    price DECIMAL(10,2) NOT NULL DEFAULT 0.00,
    currency VARCHAR(3) NOT NULL DEFAULT 'INR',
    status ENUM('draft', 'published', 'archived')
        NOT NULL DEFAULT 'draft',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,

    CONSTRAINT fk_courses_instructor
        FOREIGN KEY (instructor_id)
        REFERENCES users(id)
        ON DELETE RESTRICT,

    CONSTRAINT fk_courses_category
        FOREIGN KEY (category_id)
        REFERENCES categories(id)
        ON DELETE RESTRICT,

    CHECK (price >= 0),

    CHECK (
        (is_free = TRUE AND price = 0)
        OR
        (is_free = FALSE AND price > 0)
    ),

    INDEX idx_courses_instructor (instructor_id),
    INDEX idx_courses_category (category_id),
    INDEX idx_courses_status (status)
);

# MODULES TABLE #

CREATE TABLE modules (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    course_id BIGINT NOT NULL,
    title VARCHAR(200) NOT NULL,
    description TEXT,
    sort_order INT NOT NULL DEFAULT 1,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,

    CONSTRAINT fk_modules_course
        FOREIGN KEY (course_id)
        REFERENCES courses(id)
        ON DELETE CASCADE,

    CHECK (sort_order >= 1),

    UNIQUE (course_id, sort_order)
);

# LESSONS TABLE #

CREATE TABLE lessons (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    module_id BIGINT NOT NULL,
    title VARCHAR(200) NOT NULL,

    content_type ENUM('video', 'text', 'pdf', 'audio', 'external')
        NOT NULL,

    content_url TEXT,
    content_text TEXT,
    duration_seconds INT NOT NULL DEFAULT 0,
    is_preview BOOLEAN NOT NULL DEFAULT FALSE,
    sort_order INT NOT NULL DEFAULT 1,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,

    CONSTRAINT fk_lessons_module
        FOREIGN KEY (module_id)
        REFERENCES modules(id)
        ON DELETE CASCADE,

    CHECK (duration_seconds >= 0),
    CHECK (sort_order >= 1),

    UNIQUE (module_id, sort_order)
);

# ENROLLMENTS TABLE #

CREATE TABLE enrollments (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,

    student_id BIGINT NOT NULL,
    course_id BIGINT NOT NULL,

    enrollment_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    status ENUM('active', 'completed', 'cancelled', 'expired')
        NOT NULL DEFAULT 'active',

    progress_percentage DECIMAL(5,2) NOT NULL DEFAULT 0.00,

    completed_at TIMESTAMP NULL,

    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,

    CONSTRAINT fk_enrollments_student
        FOREIGN KEY (student_id)
        REFERENCES users(id)
        ON DELETE CASCADE,

    CONSTRAINT fk_enrollments_course
        FOREIGN KEY (course_id)
        REFERENCES courses(id)
        ON DELETE CASCADE,

    CONSTRAINT uq_student_course
        UNIQUE (student_id, course_id),

    CONSTRAINT chk_enrollment_progress
        CHECK (progress_percentage BETWEEN 0 AND 100)
);

# LESSON_PROGRESS TABE # 

CREATE TABLE lesson_progress (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,

    student_id BIGINT NOT NULL,
    lesson_id BIGINT NOT NULL,

    progress_percentage DECIMAL(5,2) NOT NULL DEFAULT 0.00,

    last_position_seconds INT NOT NULL DEFAULT 0,

    is_completed BOOLEAN NOT NULL DEFAULT FALSE,

    device_type ENUM('mobile', 'tablet', 'desktop', 'other')
        NOT NULL DEFAULT 'other',

    last_accessed_at TIMESTAMP NULL,
    completed_at TIMESTAMP NULL,

    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,

    CONSTRAINT fk_progress_student
        FOREIGN KEY (student_id)
        REFERENCES users(id)
        ON DELETE CASCADE,

    CONSTRAINT fk_progress_lesson
        FOREIGN KEY (lesson_id)
        REFERENCES lessons(id)
        ON DELETE CASCADE,

    CONSTRAINT uq_student_lesson_progress
        UNIQUE (student_id, lesson_id),

    CONSTRAINT chk_progress_percentage
        CHECK (progress_percentage BETWEEN 0 AND 100),

    CONSTRAINT chk_last_position
        CHECK (last_position_seconds >= 0)
);

# QUIZZES TABLE #

CREATE TABLE quizzes (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,

    course_id BIGINT NOT NULL,
    module_id BIGINT NULL,

    title VARCHAR(200) NOT NULL,
    description TEXT,

    total_marks DECIMAL(8,2) NOT NULL DEFAULT 100.00,
    passing_marks DECIMAL(8,2) NOT NULL DEFAULT 40.00,

    time_limit_minutes INT NOT NULL DEFAULT 30,
    max_attempts INT NOT NULL DEFAULT 1,

    is_active BOOLEAN NOT NULL DEFAULT TRUE,

    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,

    CONSTRAINT fk_quizzes_course
        FOREIGN KEY (course_id)
        REFERENCES courses(id)
        ON DELETE CASCADE,

    CONSTRAINT fk_quizzes_module
        FOREIGN KEY (module_id)
        REFERENCES modules(id)
        ON DELETE CASCADE,

    CONSTRAINT chk_quiz_marks
        CHECK (
            total_marks > 0
            AND passing_marks >= 0
            AND passing_marks <= total_marks
        ),

    CONSTRAINT chk_quiz_attempts
        CHECK (max_attempts >= 1),

    CONSTRAINT chk_quiz_time
        CHECK (time_limit_minutes >= 1)
);

# ASSESSMENTS TABLE #

CREATE TABLE assessments (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,

    course_id BIGINT NOT NULL,
    module_id BIGINT NULL,

    title VARCHAR(200) NOT NULL,
    description TEXT,

    assessment_type ENUM(
        'assignment',
        'project',
        'exam',
        'practical'
    ) NOT NULL DEFAULT 'assignment',

    total_marks DECIMAL(8,2) NOT NULL DEFAULT 100.00,
    passing_marks DECIMAL(8,2) NOT NULL DEFAULT 40.00,

    due_date DATETIME NULL,

    allow_late_submission BOOLEAN NOT NULL DEFAULT FALSE,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,

    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,

    CONSTRAINT fk_assessments_course
        FOREIGN KEY (course_id)
        REFERENCES courses(id)
        ON DELETE CASCADE,

    CONSTRAINT fk_assessments_module
        FOREIGN KEY (module_id)
        REFERENCES modules(id)
        ON DELETE CASCADE,

    CONSTRAINT chk_assessment_marks
        CHECK (
            total_marks > 0
            AND passing_marks >= 0
            AND passing_marks <= total_marks
        )
);

# CERTIFICATES TABLE #

CREATE TABLE certificates (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,

    student_id BIGINT NOT NULL,
    course_id BIGINT NOT NULL,
    enrollment_id BIGINT NOT NULL,

    certificate_number VARCHAR(100) NOT NULL UNIQUE,
    verification_code VARCHAR(100) NOT NULL UNIQUE,

    certificate_url TEXT,

    issued_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    status ENUM('issued', 'revoked')
        NOT NULL DEFAULT 'issued',

    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_certificates_student
        FOREIGN KEY (student_id)
        REFERENCES users(id)
        ON DELETE RESTRICT,

    CONSTRAINT fk_certificates_course
        FOREIGN KEY (course_id)
        REFERENCES courses(id)
        ON DELETE RESTRICT,

    CONSTRAINT fk_certificates_enrollment
        FOREIGN KEY (enrollment_id)
        REFERENCES enrollments(id)
        ON DELETE RESTRICT,

    CONSTRAINT uq_enrollment_certificate
        UNIQUE (enrollment_id)
);

# BOOKMARKS TABLE #

CREATE TABLE bookmarks (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,

    student_id BIGINT NOT NULL,
    lesson_id BIGINT NOT NULL,

    notes TEXT,

    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_bookmarks_student
        FOREIGN KEY (student_id)
        REFERENCES users(id)
        ON DELETE CASCADE,

    CONSTRAINT fk_bookmarks_lesson
        FOREIGN KEY (lesson_id)
        REFERENCES lessons(id)
        ON DELETE CASCADE,

    CONSTRAINT uq_student_lesson_bookmark
        UNIQUE (student_id, lesson_id)
);
