--
-- PostgreSQL database dump
--

\restrict 6eDvUIjuyuLkihPhbXFavTgB9EFLXUv0WIpsRUeF3fB830FhRmOYkUhoa1IMGxY

-- Dumped from database version 16.14
-- Dumped by pg_dump version 16.14

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

--
-- Name: set_updated_at(); Type: FUNCTION; Schema: public; Owner: -
--

CREATE FUNCTION public.set_updated_at() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$;


SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: admin_questions; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.admin_questions (
    id integer NOT NULL,
    admin_test_id integer NOT NULL,
    question_text text NOT NULL,
    option_a character varying(500),
    option_b character varying(500),
    option_c character varying(500),
    option_d character varying(500),
    correct_answer character varying(10),
    order_num integer DEFAULT 1 NOT NULL,
    section_id integer,
    question_type character varying(10) DEFAULT 'mcq'::character varying NOT NULL,
    accepted_answers text,
    CONSTRAINT chk_admin_questions_answer CHECK (((((question_type)::text = 'mcq'::text) AND ((correct_answer)::text = ANY ((ARRAY['A'::character varying, 'B'::character varying, 'C'::character varying, 'D'::character varying])::text[]))) OR (((question_type)::text = 'tfng'::text) AND ((correct_answer)::text = ANY ((ARRAY['TRUE'::character varying, 'FALSE'::character varying, 'NOT_GIVEN'::character varying])::text[]))) OR (((question_type)::text = 'fill'::text) AND (accepted_answers IS NOT NULL))))
);


--
-- Name: admin_questions_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.admin_questions_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: admin_questions_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.admin_questions_id_seq OWNED BY public.admin_questions.id;


--
-- Name: admin_test_answers; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.admin_test_answers (
    id integer NOT NULL,
    result_id integer NOT NULL,
    question_id integer NOT NULL,
    chosen character varying(200),
    is_correct smallint DEFAULT 0 NOT NULL
);


--
-- Name: admin_test_answers_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.admin_test_answers_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: admin_test_answers_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.admin_test_answers_id_seq OWNED BY public.admin_test_answers.id;


--
-- Name: admin_test_results; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.admin_test_results (
    id integer NOT NULL,
    user_id integer NOT NULL,
    admin_test_id integer NOT NULL,
    score numeric(6,2) NOT NULL,
    correct integer DEFAULT 0 NOT NULL,
    total integer DEFAULT 0 NOT NULL,
    passed smallint DEFAULT 0 NOT NULL,
    submitted_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP
);


--
-- Name: admin_test_results_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.admin_test_results_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: admin_test_results_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.admin_test_results_id_seq OWNED BY public.admin_test_results.id;


--
-- Name: admin_tests; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.admin_tests (
    id integer NOT NULL,
    title character varying(200) NOT NULL,
    type character varying(10) NOT NULL,
    category_id integer,
    skill character varying(50),
    difficulty character varying(50),
    description text,
    duration_minutes integer DEFAULT 60 NOT NULL,
    num_questions integer DEFAULT 30 NOT NULL,
    pass_percent smallint DEFAULT 60 NOT NULL,
    status character varying(10) DEFAULT 'active'::character varying NOT NULL,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP,
    max_attempts smallint DEFAULT 0 NOT NULL,
    shuffle_questions smallint DEFAULT 0 NOT NULL,
    shuffle_options smallint DEFAULT 0 NOT NULL,
    CONSTRAINT admin_tests_status_check CHECK (((status)::text = ANY ((ARRAY['active'::character varying, 'draft'::character varying])::text[]))),
    CONSTRAINT admin_tests_type_check CHECK (((type)::text = ANY ((ARRAY['test_thu'::character varying, 'luyen_de'::character varying])::text[])))
);


--
-- Name: admin_tests_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.admin_tests_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: admin_tests_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.admin_tests_id_seq OWNED BY public.admin_tests.id;


--
-- Name: ai_explanations; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.ai_explanations (
    id integer NOT NULL,
    kind character varying(10) NOT NULL,
    question_id integer NOT NULL,
    chosen_key character varying(200) DEFAULT ''::character varying NOT NULL,
    content_hash character(64) NOT NULL,
    explanation text NOT NULL,
    model character varying(60),
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT ai_explanations_kind_check CHECK (((kind)::text = ANY ((ARRAY['course'::character varying, 'admin'::character varying])::text[])))
);


--
-- Name: ai_explanations_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.ai_explanations_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: ai_explanations_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.ai_explanations_id_seq OWNED BY public.ai_explanations.id;


--
-- Name: ai_insights; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.ai_insights (
    id integer NOT NULL,
    user_id integer NOT NULL,
    report text NOT NULL,
    profile text NOT NULL,
    model character varying(60),
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP
);


--
-- Name: ai_insights_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.ai_insights_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: ai_insights_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.ai_insights_id_seq OWNED BY public.ai_insights.id;


--
-- Name: ai_usage; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.ai_usage (
    id integer NOT NULL,
    user_id integer,
    feature character varying(20) NOT NULL,
    status character varying(10) NOT NULL,
    model character varying(60),
    input_tokens integer,
    output_tokens integer,
    error_code character varying(30),
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP,
    guard character varying(20),
    CONSTRAINT ai_usage_feature_check CHECK (((feature)::text = ANY ((ARRAY['explain'::character varying, 'insights'::character varying, 'writing'::character varying, 'generate'::character varying, 'ask'::character varying])::text[]))),
    CONSTRAINT ai_usage_status_check CHECK (((status)::text = ANY ((ARRAY['ok'::character varying, 'cached'::character varying, 'error'::character varying])::text[])))
);


--
-- Name: ai_usage_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.ai_usage_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: ai_usage_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.ai_usage_id_seq OWNED BY public.ai_usage.id;


--
-- Name: categories; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.categories (
    id integer NOT NULL,
    name character varying(100) NOT NULL,
    type character varying(10) NOT NULL,
    description text,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT categories_type_check CHECK (((type)::text = ANY ((ARRAY['IELTS'::character varying, 'TOEFL'::character varying, 'TOEIC'::character varying])::text[])))
);


--
-- Name: categories_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.categories_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: categories_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.categories_id_seq OWNED BY public.categories.id;


--
-- Name: contact_messages; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.contact_messages (
    id integer NOT NULL,
    user_id integer,
    name character varying(100) NOT NULL,
    email character varying(150) NOT NULL,
    topic character varying(20) DEFAULT 'other'::character varying NOT NULL,
    message text NOT NULL,
    status character varying(10) DEFAULT 'new'::character varying NOT NULL,
    handled_at timestamp with time zone,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT contact_messages_status_check CHECK (((status)::text = ANY ((ARRAY['new'::character varying, 'done'::character varying])::text[]))),
    CONSTRAINT contact_messages_topic_check CHECK (((topic)::text = ANY ((ARRAY['account'::character varying, 'course'::character varying, 'payment'::character varying, 'technical'::character varying, 'other'::character varying])::text[])))
);


--
-- Name: contact_messages_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.contact_messages_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: contact_messages_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.contact_messages_id_seq OWNED BY public.contact_messages.id;


--
-- Name: contact_replies; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.contact_replies (
    id integer NOT NULL,
    message_id integer NOT NULL,
    user_id integer,
    is_staff smallint DEFAULT 0 NOT NULL,
    content text NOT NULL,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP
);


--
-- Name: contact_replies_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.contact_replies_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: contact_replies_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.contact_replies_id_seq OWNED BY public.contact_replies.id;


--
-- Name: course_reviews; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.course_reviews (
    id integer NOT NULL,
    course_id integer NOT NULL,
    user_id integer NOT NULL,
    rating smallint NOT NULL,
    comment text,
    teacher_reply text,
    replied_at timestamp with time zone,
    hidden smallint DEFAULT 0 NOT NULL,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP,
    updated_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT course_reviews_rating_check CHECK (((rating >= 1) AND (rating <= 5)))
);


--
-- Name: course_reviews_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.course_reviews_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: course_reviews_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.course_reviews_id_seq OWNED BY public.course_reviews.id;


--
-- Name: courses; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.courses (
    id integer NOT NULL,
    category_id integer,
    teacher_id integer NOT NULL,
    title character varying(200) NOT NULL,
    band_from character varying(20) DEFAULT ''::character varying NOT NULL,
    band_to character varying(20) DEFAULT ''::character varying NOT NULL,
    level character varying(20) DEFAULT 'Cơ bản'::character varying NOT NULL,
    description text,
    thumbnail character varying(500),
    price numeric(12,0) DEFAULT 0 NOT NULL,
    status character varying(10) DEFAULT 'draft'::character varying NOT NULL,
    reject_reason text,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP,
    updated_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP,
    due_weekday smallint,
    due_time time without time zone,
    objectives text,
    submitted_at timestamp with time zone,
    reviewed_at timestamp with time zone,
    published_at timestamp with time zone,
    CONSTRAINT chk_courses_due CHECK ((((due_weekday IS NULL) = (due_time IS NULL)) AND ((due_weekday IS NULL) OR ((due_weekday >= 1) AND (due_weekday <= 7))))),
    CONSTRAINT courses_level_check CHECK (((level)::text = ANY ((ARRAY['Cơ bản'::character varying, 'Trung cấp'::character varying, 'Nâng cao'::character varying])::text[]))),
    CONSTRAINT courses_status_check CHECK (((status)::text = ANY ((ARRAY['draft'::character varying, 'pending'::character varying, 'active'::character varying, 'locked'::character varying, 'rejected'::character varying])::text[])))
);


--
-- Name: courses_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.courses_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: courses_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.courses_id_seq OWNED BY public.courses.id;


--
-- Name: email_codes; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.email_codes (
    id integer NOT NULL,
    user_id integer NOT NULL,
    purpose character varying(20) NOT NULL,
    code_hash character(64) NOT NULL,
    attempts smallint DEFAULT 0 NOT NULL,
    expires_at timestamp with time zone NOT NULL,
    used_at timestamp with time zone,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT email_codes_purpose_check CHECK (((purpose)::text = ANY ((ARRAY['reset_password'::character varying, 'verify_email'::character varying, 'change_password'::character varying])::text[])))
);


--
-- Name: email_codes_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.email_codes_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: email_codes_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.email_codes_id_seq OWNED BY public.email_codes.id;


--
-- Name: email_reminders; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.email_reminders (
    id integer NOT NULL,
    user_id integer NOT NULL,
    dedupe_key character varying(150) NOT NULL,
    sent_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP
);


--
-- Name: email_reminders_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.email_reminders_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: email_reminders_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.email_reminders_id_seq OWNED BY public.email_reminders.id;


--
-- Name: enrollments; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.enrollments (
    id integer NOT NULL,
    user_id integer NOT NULL,
    course_id integer NOT NULL,
    progress_percent smallint DEFAULT 0 NOT NULL,
    status character varying(10) DEFAULT 'pending'::character varying NOT NULL,
    enrolled_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP,
    activated_at timestamp with time zone,
    price numeric(12,0),
    CONSTRAINT enrollments_status_check CHECK (((status)::text = ANY ((ARRAY['pending'::character varying, 'active'::character varying, 'completed'::character varying, 'rejected'::character varying, 'paused'::character varying])::text[])))
);


--
-- Name: enrollments_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.enrollments_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: enrollments_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.enrollments_id_seq OWNED BY public.enrollments.id;


--
-- Name: feedback; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.feedback (
    id integer NOT NULL,
    user_id integer NOT NULL,
    course_id integer NOT NULL,
    lecture_id integer,
    message text NOT NULL,
    reply text,
    replied_by integer,
    replied_at timestamp with time zone,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP
);


--
-- Name: feedback_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.feedback_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: feedback_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.feedback_id_seq OWNED BY public.feedback.id;


--
-- Name: learning_days; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.learning_days (
    user_id integer NOT NULL,
    day date NOT NULL,
    video_seconds integer DEFAULT 0 NOT NULL
);


--
-- Name: lecture_answers; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.lecture_answers (
    id integer NOT NULL,
    question_id integer NOT NULL,
    user_id integer NOT NULL,
    content text NOT NULL,
    is_teacher smallint DEFAULT 0 NOT NULL,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP
);


--
-- Name: lecture_answers_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.lecture_answers_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: lecture_answers_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.lecture_answers_id_seq OWNED BY public.lecture_answers.id;


--
-- Name: lecture_progress; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.lecture_progress (
    id integer NOT NULL,
    user_id integer NOT NULL,
    lecture_id integer NOT NULL,
    completed smallint DEFAULT 0 NOT NULL,
    watched_at timestamp with time zone,
    watched_ranges text,
    watched_seconds integer DEFAULT 0 NOT NULL,
    last_position integer DEFAULT 0 NOT NULL,
    last_watched_at timestamp with time zone
);


--
-- Name: lecture_progress_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.lecture_progress_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: lecture_progress_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.lecture_progress_id_seq OWNED BY public.lecture_progress.id;


--
-- Name: lecture_questions; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.lecture_questions (
    id integer NOT NULL,
    lecture_id integer NOT NULL,
    course_id integer NOT NULL,
    user_id integer NOT NULL,
    content text NOT NULL,
    video_time integer,
    status character varying(10) DEFAULT 'open'::character varying NOT NULL,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP,
    updated_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT lecture_questions_status_check CHECK (((status)::text = ANY ((ARRAY['open'::character varying, 'answered'::character varying, 'resolved'::character varying])::text[])))
);


--
-- Name: lecture_questions_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.lecture_questions_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: lecture_questions_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.lecture_questions_id_seq OWNED BY public.lecture_questions.id;


--
-- Name: lectures; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.lectures (
    id integer NOT NULL,
    course_id integer NOT NULL,
    title character varying(200) NOT NULL,
    skill character varying(20) DEFAULT 'Listening'::character varying NOT NULL,
    video_url character varying(500),
    video_path character varying(255),
    video_size bigint,
    video_duration integer,
    duration_minutes integer,
    description text,
    order_num integer DEFAULT 1 NOT NULL,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP,
    week_number smallint,
    CONSTRAINT chk_lectures_week CHECK (((week_number IS NULL) OR ((week_number >= 1) AND (week_number <= 52)))),
    CONSTRAINT lectures_skill_check CHECK (((skill)::text = ANY ((ARRAY['Listening'::character varying, 'Reading'::character varying, 'Writing'::character varying, 'Speaking'::character varying, 'Grammar'::character varying, 'Vocabulary'::character varying])::text[])))
);


--
-- Name: lectures_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.lectures_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: lectures_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.lectures_id_seq OWNED BY public.lectures.id;


--
-- Name: materials; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.materials (
    id integer NOT NULL,
    course_id integer NOT NULL,
    lecture_id integer,
    teacher_id integer NOT NULL,
    filename character varying(255) NOT NULL,
    filepath character varying(500) NOT NULL,
    filesize integer,
    filetype character varying(100),
    description character varying(255),
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP,
    text_content text
);


--
-- Name: materials_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.materials_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: materials_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.materials_id_seq OWNED BY public.materials.id;


--
-- Name: notifications; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.notifications (
    id integer NOT NULL,
    user_id integer NOT NULL,
    type character varying(30) NOT NULL,
    title character varying(200) NOT NULL,
    body text,
    link character varying(300),
    dedupe_key character varying(150),
    read_at timestamp with time zone,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP
);


--
-- Name: notifications_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.notifications_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: notifications_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.notifications_id_seq OWNED BY public.notifications.id;


--
-- Name: payments; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.payments (
    id integer NOT NULL,
    user_id integer NOT NULL,
    course_id integer NOT NULL,
    enrollment_id integer,
    provider character varying(10) DEFAULT 'vnpay'::character varying NOT NULL,
    txn_ref character varying(40) NOT NULL,
    amount numeric(12,0) NOT NULL,
    status character varying(10) DEFAULT 'pending'::character varying NOT NULL,
    response_code character varying(10),
    transaction_no character varying(30),
    bank_code character varying(20),
    pay_date character varying(14),
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP,
    paid_at timestamp with time zone,
    CONSTRAINT payments_status_check CHECK (((status)::text = ANY ((ARRAY['pending'::character varying, 'paid'::character varying, 'failed'::character varying])::text[])))
);


--
-- Name: payments_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.payments_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: payments_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.payments_id_seq OWNED BY public.payments.id;


--
-- Name: placement_results; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.placement_results (
    id integer NOT NULL,
    user_id integer NOT NULL,
    exam character varying(10) NOT NULL,
    correct smallint NOT NULL,
    total smallint NOT NULL,
    band character varying(20) NOT NULL,
    level character varying(20) NOT NULL,
    skills text NOT NULL,
    answers text NOT NULL,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT placement_results_exam_check CHECK (((exam)::text = ANY ((ARRAY['ielts'::character varying, 'toefl'::character varying, 'toeic'::character varying])::text[])))
);


--
-- Name: placement_results_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.placement_results_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: placement_results_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.placement_results_id_seq OWNED BY public.placement_results.id;


--
-- Name: questions; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.questions (
    id integer NOT NULL,
    test_id integer NOT NULL,
    question_text text NOT NULL,
    option_a character varying(500),
    option_b character varying(500),
    option_c character varying(500),
    option_d character varying(500),
    correct_answer character varying(10),
    order_num integer DEFAULT 1 NOT NULL,
    section_id integer,
    question_type character varying(10) DEFAULT 'mcq'::character varying NOT NULL,
    accepted_answers text,
    CONSTRAINT chk_questions_answer CHECK (((((question_type)::text = 'mcq'::text) AND ((correct_answer)::text = ANY ((ARRAY['A'::character varying, 'B'::character varying, 'C'::character varying, 'D'::character varying])::text[]))) OR (((question_type)::text = 'tfng'::text) AND ((correct_answer)::text = ANY ((ARRAY['TRUE'::character varying, 'FALSE'::character varying, 'NOT_GIVEN'::character varying])::text[]))) OR (((question_type)::text = 'fill'::text) AND (accepted_answers IS NOT NULL))))
);


--
-- Name: questions_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.questions_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: questions_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.questions_id_seq OWNED BY public.questions.id;


--
-- Name: teacher_feedback; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.teacher_feedback (
    id integer NOT NULL,
    teacher_id integer NOT NULL,
    student_id integer NOT NULL,
    course_id integer NOT NULL,
    lecture_id integer NOT NULL,
    content text NOT NULL,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP,
    updated_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP
);


--
-- Name: teacher_feedback_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.teacher_feedback_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: teacher_feedback_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.teacher_feedback_id_seq OWNED BY public.teacher_feedback.id;


--
-- Name: test_answers; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.test_answers (
    id integer NOT NULL,
    result_id integer NOT NULL,
    question_id integer NOT NULL,
    chosen character varying(200),
    is_correct smallint DEFAULT 0 NOT NULL
);


--
-- Name: test_answers_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.test_answers_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: test_answers_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.test_answers_id_seq OWNED BY public.test_answers.id;


--
-- Name: test_attempts; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.test_attempts (
    id integer NOT NULL,
    user_id integer NOT NULL,
    test_id integer,
    admin_test_id integer,
    started_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    deadline_at timestamp with time zone,
    question_order text NOT NULL,
    option_orders text DEFAULT '{}'::text NOT NULL,
    answers text DEFAULT '{}'::text NOT NULL,
    audio_plays text DEFAULT '{}'::text NOT NULL,
    saved_at timestamp with time zone,
    submitted_at timestamp with time zone,
    result_id integer,
    time_expired smallint DEFAULT 0 NOT NULL,
    CONSTRAINT chk_test_attempts_kind CHECK (((test_id IS NULL) <> (admin_test_id IS NULL)))
);


--
-- Name: test_attempts_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.test_attempts_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: test_attempts_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.test_attempts_id_seq OWNED BY public.test_attempts.id;


--
-- Name: test_results; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.test_results (
    id integer NOT NULL,
    user_id integer NOT NULL,
    test_id integer NOT NULL,
    score numeric(6,2) NOT NULL,
    passed smallint DEFAULT 0 NOT NULL,
    submitted_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP,
    correct integer,
    total integer,
    due_at timestamp with time zone,
    is_late smallint DEFAULT 0 NOT NULL
);


--
-- Name: test_results_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.test_results_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: test_results_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.test_results_id_seq OWNED BY public.test_results.id;


--
-- Name: test_sections; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.test_sections (
    id integer NOT NULL,
    test_id integer,
    admin_test_id integer,
    type character varying(10) NOT NULL,
    title character varying(200),
    instructions text,
    audio_path character varying(255),
    audio_size bigint,
    audio_duration integer,
    max_plays smallint DEFAULT 0 NOT NULL,
    transcript text,
    passage text,
    order_num integer DEFAULT 1 NOT NULL,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT chk_sections_owner CHECK (((test_id IS NULL) <> (admin_test_id IS NULL))),
    CONSTRAINT test_sections_type_check CHECK (((type)::text = ANY ((ARRAY['listening'::character varying, 'reading'::character varying])::text[])))
);


--
-- Name: test_sections_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.test_sections_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: test_sections_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.test_sections_id_seq OWNED BY public.test_sections.id;


--
-- Name: tests; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.tests (
    id integer NOT NULL,
    course_id integer NOT NULL,
    lecture_id integer,
    title character varying(200) NOT NULL,
    duration_minutes integer DEFAULT 30 NOT NULL,
    num_questions integer DEFAULT 20 NOT NULL,
    pass_percent smallint DEFAULT 60 NOT NULL,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP,
    max_attempts smallint DEFAULT 0 NOT NULL,
    shuffle_questions smallint DEFAULT 0 NOT NULL,
    shuffle_options smallint DEFAULT 0 NOT NULL
);


--
-- Name: tests_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.tests_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: tests_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.tests_id_seq OWNED BY public.tests.id;


--
-- Name: user_sessions; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.user_sessions (
    sid character varying NOT NULL,
    sess json NOT NULL,
    expire timestamp(6) without time zone NOT NULL
);


--
-- Name: users; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.users (
    id integer NOT NULL,
    name character varying(100) NOT NULL,
    email character varying(150) NOT NULL,
    password character varying(255) NOT NULL,
    role character varying(10) DEFAULT 'user'::character varying NOT NULL,
    phone character varying(20),
    specialty character varying(10),
    avatar character varying(255),
    cv_url character varying(255),
    status character varying(10) DEFAULT 'active'::character varying NOT NULL,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP,
    updated_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP,
    sound_effects smallint DEFAULT 1 NOT NULL,
    totp_enabled smallint DEFAULT 0 NOT NULL,
    totp_secret character varying(64),
    totp_pending_secret character varying(64),
    totp_recovery_codes text,
    deleted_at timestamp with time zone,
    email_verified_at timestamp with time zone,
    email_reminders smallint DEFAULT 1 NOT NULL,
    session_version integer DEFAULT 0 NOT NULL,
    bio text,
    ai_language character varying(5) DEFAULT 'en'::character varying NOT NULL,
    ui_language character varying(5) DEFAULT 'vi'::character varying NOT NULL,
    CONSTRAINT users_ai_language_check CHECK (((ai_language)::text = ANY ((ARRAY['vi'::character varying, 'en'::character varying])::text[]))),
    CONSTRAINT users_role_check CHECK (((role)::text = ANY ((ARRAY['admin'::character varying, 'gv'::character varying, 'user'::character varying])::text[]))),
    CONSTRAINT users_specialty_check CHECK (((specialty)::text = ANY ((ARRAY['IELTS'::character varying, 'TOEFL'::character varying, 'TOEIC'::character varying])::text[]))),
    CONSTRAINT users_status_check CHECK (((status)::text = ANY ((ARRAY['active'::character varying, 'locked'::character varying])::text[]))),
    CONSTRAINT users_ui_language_check CHECK (((ui_language)::text = ANY ((ARRAY['vi'::character varying, 'en'::character varying])::text[])))
);


--
-- Name: users_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.users_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: users_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.users_id_seq OWNED BY public.users.id;


--
-- Name: writing_prompts; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.writing_prompts (
    id integer NOT NULL,
    task_type character varying(20) NOT NULL,
    title character varying(200) NOT NULL,
    prompt_text text NOT NULL,
    min_words smallint DEFAULT 250 NOT NULL,
    time_minutes smallint DEFAULT 40 NOT NULL,
    status character varying(10) DEFAULT 'active'::character varying NOT NULL,
    created_by integer,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT writing_prompts_status_check CHECK (((status)::text = ANY ((ARRAY['active'::character varying, 'draft'::character varying, 'personal'::character varying])::text[]))),
    CONSTRAINT writing_prompts_task_type_check CHECK (((task_type)::text = ANY ((ARRAY['ielts_task1'::character varying, 'ielts_task2'::character varying, 'toefl_discussion'::character varying, 'toeic_opinion'::character varying])::text[])))
);


--
-- Name: writing_prompts_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.writing_prompts_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: writing_prompts_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.writing_prompts_id_seq OWNED BY public.writing_prompts.id;


--
-- Name: writing_submissions; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.writing_submissions (
    id integer NOT NULL,
    user_id integer NOT NULL,
    prompt_id integer NOT NULL,
    essay text NOT NULL,
    word_count integer NOT NULL,
    status character varying(10) DEFAULT 'grading'::character varying NOT NULL,
    overall_score numeric(3,1),
    scale_max numeric(3,1),
    result text,
    error character varying(200),
    model character varying(60),
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP,
    graded_at timestamp with time zone,
    integrity text,
    CONSTRAINT writing_submissions_status_check CHECK (((status)::text = ANY ((ARRAY['grading'::character varying, 'graded'::character varying, 'failed'::character varying])::text[])))
);


--
-- Name: writing_submissions_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.writing_submissions_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: writing_submissions_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.writing_submissions_id_seq OWNED BY public.writing_submissions.id;


--
-- Name: admin_questions id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.admin_questions ALTER COLUMN id SET DEFAULT nextval('public.admin_questions_id_seq'::regclass);


--
-- Name: admin_test_answers id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.admin_test_answers ALTER COLUMN id SET DEFAULT nextval('public.admin_test_answers_id_seq'::regclass);


--
-- Name: admin_test_results id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.admin_test_results ALTER COLUMN id SET DEFAULT nextval('public.admin_test_results_id_seq'::regclass);


--
-- Name: admin_tests id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.admin_tests ALTER COLUMN id SET DEFAULT nextval('public.admin_tests_id_seq'::regclass);


--
-- Name: ai_explanations id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.ai_explanations ALTER COLUMN id SET DEFAULT nextval('public.ai_explanations_id_seq'::regclass);


--
-- Name: ai_insights id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.ai_insights ALTER COLUMN id SET DEFAULT nextval('public.ai_insights_id_seq'::regclass);


--
-- Name: ai_usage id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.ai_usage ALTER COLUMN id SET DEFAULT nextval('public.ai_usage_id_seq'::regclass);


--
-- Name: categories id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.categories ALTER COLUMN id SET DEFAULT nextval('public.categories_id_seq'::regclass);


--
-- Name: contact_messages id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.contact_messages ALTER COLUMN id SET DEFAULT nextval('public.contact_messages_id_seq'::regclass);


--
-- Name: contact_replies id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.contact_replies ALTER COLUMN id SET DEFAULT nextval('public.contact_replies_id_seq'::regclass);


--
-- Name: course_reviews id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.course_reviews ALTER COLUMN id SET DEFAULT nextval('public.course_reviews_id_seq'::regclass);


--
-- Name: courses id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.courses ALTER COLUMN id SET DEFAULT nextval('public.courses_id_seq'::regclass);


--
-- Name: email_codes id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.email_codes ALTER COLUMN id SET DEFAULT nextval('public.email_codes_id_seq'::regclass);


--
-- Name: email_reminders id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.email_reminders ALTER COLUMN id SET DEFAULT nextval('public.email_reminders_id_seq'::regclass);


--
-- Name: enrollments id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.enrollments ALTER COLUMN id SET DEFAULT nextval('public.enrollments_id_seq'::regclass);


--
-- Name: feedback id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.feedback ALTER COLUMN id SET DEFAULT nextval('public.feedback_id_seq'::regclass);


--
-- Name: lecture_answers id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.lecture_answers ALTER COLUMN id SET DEFAULT nextval('public.lecture_answers_id_seq'::regclass);


--
-- Name: lecture_progress id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.lecture_progress ALTER COLUMN id SET DEFAULT nextval('public.lecture_progress_id_seq'::regclass);


--
-- Name: lecture_questions id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.lecture_questions ALTER COLUMN id SET DEFAULT nextval('public.lecture_questions_id_seq'::regclass);


--
-- Name: lectures id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.lectures ALTER COLUMN id SET DEFAULT nextval('public.lectures_id_seq'::regclass);


--
-- Name: materials id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.materials ALTER COLUMN id SET DEFAULT nextval('public.materials_id_seq'::regclass);


--
-- Name: notifications id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.notifications ALTER COLUMN id SET DEFAULT nextval('public.notifications_id_seq'::regclass);


--
-- Name: payments id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.payments ALTER COLUMN id SET DEFAULT nextval('public.payments_id_seq'::regclass);


--
-- Name: placement_results id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.placement_results ALTER COLUMN id SET DEFAULT nextval('public.placement_results_id_seq'::regclass);


--
-- Name: questions id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.questions ALTER COLUMN id SET DEFAULT nextval('public.questions_id_seq'::regclass);


--
-- Name: teacher_feedback id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.teacher_feedback ALTER COLUMN id SET DEFAULT nextval('public.teacher_feedback_id_seq'::regclass);


--
-- Name: test_answers id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.test_answers ALTER COLUMN id SET DEFAULT nextval('public.test_answers_id_seq'::regclass);


--
-- Name: test_attempts id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.test_attempts ALTER COLUMN id SET DEFAULT nextval('public.test_attempts_id_seq'::regclass);


--
-- Name: test_results id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.test_results ALTER COLUMN id SET DEFAULT nextval('public.test_results_id_seq'::regclass);


--
-- Name: test_sections id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.test_sections ALTER COLUMN id SET DEFAULT nextval('public.test_sections_id_seq'::regclass);


--
-- Name: tests id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tests ALTER COLUMN id SET DEFAULT nextval('public.tests_id_seq'::regclass);


--
-- Name: users id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.users ALTER COLUMN id SET DEFAULT nextval('public.users_id_seq'::regclass);


--
-- Name: writing_prompts id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.writing_prompts ALTER COLUMN id SET DEFAULT nextval('public.writing_prompts_id_seq'::regclass);


--
-- Name: writing_submissions id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.writing_submissions ALTER COLUMN id SET DEFAULT nextval('public.writing_submissions_id_seq'::regclass);


--
-- Data for Name: admin_questions; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.admin_questions (id, admin_test_id, question_text, option_a, option_b, option_c, option_d, correct_answer, order_num, section_id, question_type, accepted_answers) FROM stdin;
1	1	Linh lives with her family.	\N	\N	\N	\N	FALSE	1	7	tfng	\N
2	1	Linh goes jogging every morning.	\N	\N	\N	\N	TRUE	2	7	tfng	\N
3	1	Linh's apartment has three bedrooms.	\N	\N	\N	\N	NOT_GIVEN	3	7	tfng	\N
4	1	Linh works at a bookstore two days a week.	\N	\N	\N	\N	TRUE	4	7	tfng	\N
5	1	What does Linh often do at weekends?	She studies at the library.	She visits her grandparents.	She works at the bookstore.	She goes to the cinema.	B	5	7	mcq	\N
6	1	She ___ to school every day.	go	goes	going	gone	B	6	\N	mcq	\N
7	1	Water ___ at 100 degrees Celsius.	boil	boils	boiling	is boil	B	7	\N	mcq	\N
8	1	How often ___ you check your email?	do	does	are	is	A	8	\N	mcq	\N
9	1	She ___ (study) English three times a week.	\N	\N	\N	\N	\N	9	\N	fill	["studies"]
10	1	Cats ___ (not / like) water.	\N	\N	\N	\N	\N	10	\N	fill	["don't like","do not like"]
11	2	The cafeteria serves hot meals all day.	\N	\N	\N	\N	FALSE	1	8	tfng	\N
12	2	Employees can order dinner online.	\N	\N	\N	\N	TRUE	2	8	tfng	\N
13	2	The cafeteria is open on Saturdays.	\N	\N	\N	\N	FALSE	3	8	tfng	\N
14	2	The cafeteria changes its prices every month.	\N	\N	\N	\N	NOT_GIVEN	4	8	tfng	\N
15	2	What time does the cafeteria close on weekdays?	7:00 a.m.	11:30 a.m.	3:00 p.m.	4:00 p.m.	C	5	8	mcq	\N
16	2	The meeting ___ at 9 a.m. every Monday.	start	starts	starting	is start	B	6	\N	mcq	\N
17	2	Our company ___ office supplies to local schools.	provide	provides	providing	are provide	B	7	\N	mcq	\N
18	2	Most employees ___ to work by bus.	commutes	commute	commuting	is commute	B	8	\N	mcq	\N
19	2	The report ___ the sales figures for each quarter.	show	shows	showing	are show	B	9	\N	mcq	\N
20	2	The manager ___ (check) the reports every Friday.	\N	\N	\N	\N	\N	10	\N	fill	["checks"]
21	3	The sun causes water to evaporate.	\N	\N	\N	\N	TRUE	1	9	tfng	\N
22	3	Clouds form when water vapor becomes warmer.	\N	\N	\N	\N	FALSE	2	9	tfng	\N
23	3	Transpiration happens through the roots of plants.	\N	\N	\N	\N	FALSE	3	9	tfng	\N
24	3	Snow falls more often than rain.	\N	\N	\N	\N	NOT_GIVEN	4	9	tfng	\N
25	3	What is transpiration?	Water falling as rain	Water vapor released by plants	Water moving into oceans	Clouds forming in the sky	B	5	9	mcq	\N
26	3	The sun ___ in the east.	rise	rises	rising	rose	B	6	\N	mcq	\N
27	3	Plants ___ sunlight to make their food.	needs	need	needing	is need	B	7	\N	mcq	\N
28	3	Many people believe that exercise ___ mental health.	improve	improves	improving	are improve	B	8	\N	mcq	\N
29	3	Bees ___ (make) honey from flowers.	\N	\N	\N	\N	\N	9	\N	fill	["make"]
30	3	The train ___ (leave) at 7:30 every morning.	\N	\N	\N	\N	\N	10	\N	fill	["leaves"]
31	4	She ___ to school every day.	go	goes	going	gone	B	1	\N	mcq	\N
32	4	They ___ students at this university.	is	am	are	be	C	2	\N	mcq	\N
33	4	___ he work in a bank?	Do	Does	Is	Are	B	3	\N	mcq	\N
34	4	I ___ coffee in the morning.	doesn't drink	don't drink	not drink	am not drink	B	4	\N	mcq	\N
35	4	We ___ happy with the result.	is	am	are	be	C	5	\N	mcq	\N
36	4	My sister ___ like spicy food.	don't	doesn't	isn't	not	B	6	\N	mcq	\N
37	4	He ___ (watch) TV every evening.	\N	\N	\N	\N	\N	7	\N	fill	["watches"]
38	4	I ___ (be) a student at EngPro.	\N	\N	\N	\N	\N	8	\N	fill	["am"]
39	4	___ (do) your teacher give homework every day?	\N	\N	\N	\N	\N	9	\N	fill	["does"]
40	4	Cats ___ (not / like) water.	\N	\N	\N	\N	\N	10	\N	fill	["don't like","do not like"]
41	5	The meeting ___ at 9 a.m. every Monday.	start	starts	starting	is start	B	1	\N	mcq	\N
42	5	Our company ___ office supplies to local schools.	provide	provides	providing	are provide	B	2	\N	mcq	\N
43	5	Most employees ___ to work by bus.	commutes	commute	commuting	is commute	B	3	\N	mcq	\N
44	5	The report ___ the sales figures for each quarter.	show	shows	showing	are show	B	4	\N	mcq	\N
45	5	The library ___ at 8 p.m. on weekdays.	close	closes	closing	are close	B	5	\N	mcq	\N
46	5	The manager ___ (check) the reports every Friday.	\N	\N	\N	\N	\N	6	\N	fill	["checks"]
47	5	The shop ___ (not / open) on Sundays.	\N	\N	\N	\N	\N	7	\N	fill	["doesn't open","does not open"]
48	5	The train ___ (leave) at 7:30 every morning.	\N	\N	\N	\N	\N	8	\N	fill	["leaves"]
49	6	The sun causes water to evaporate.	\N	\N	\N	\N	TRUE	1	10	tfng	\N
50	6	Clouds form when water vapor becomes warmer.	\N	\N	\N	\N	FALSE	2	10	tfng	\N
51	6	Transpiration happens through the roots of plants.	\N	\N	\N	\N	FALSE	3	10	tfng	\N
52	6	Snow falls more often than rain.	\N	\N	\N	\N	NOT_GIVEN	4	10	tfng	\N
53	6	What is transpiration?	Water falling as rain	Water vapor released by plants	Water moving into oceans	Clouds forming in the sky	B	5	10	mcq	\N
\.


--
-- Data for Name: admin_test_answers; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.admin_test_answers (id, result_id, question_id, chosen, is_correct) FROM stdin;
\.


--
-- Data for Name: admin_test_results; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.admin_test_results (id, user_id, admin_test_id, score, correct, total, passed, submitted_at) FROM stdin;
\.


--
-- Data for Name: admin_tests; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.admin_tests (id, title, type, category_id, skill, difficulty, description, duration_minutes, num_questions, pass_percent, status, created_at, max_attempts, shuffle_questions, shuffle_options) FROM stdin;
1	IELTS Mini Test: Grammar & Reading	test_thu	1	full	medium	Đề rút gọn 10 câu gồm ngữ pháp và một bài đọc True / False / Not Given, làm trong 20 phút để ước lượng band hiện tại.	20	10	60	active	2026-08-08 12:15:00+00	0	0	0
2	TOEIC Mini Test: Part 5 & Part 7	test_thu	3	reading	medium	Mô phỏng Part 5 và Part 7 của đề TOEIC Reading với ngữ cảnh công sở, 10 câu trong 20 phút.	20	10	60	active	2026-08-08 12:15:00+00	0	0	0
3	TOEFL Mini Test: Academic Reading	test_thu	2	reading	hard	Bài đọc học thuật về vòng tuần hoàn của nước kèm câu hỏi ngữ pháp, 10 câu trong 20 phút.	20	10	60	active	2026-08-08 12:15:00+00	0	0	0
4	Luyện ngữ pháp: Thì hiện tại đơn	luyen_de	1	\N	easy	10 câu trắc nghiệm và điền từ về công thức, cách dùng thì hiện tại đơn.	15	10	60	active	2026-08-08 12:15:00+00	0	0	0
5	TOEIC Part 5: Chia động từ	luyen_de	3	reading	medium	Luyện nhanh các câu chia động từ thường gặp trong Part 5 của đề TOEIC.	10	8	60	active	2026-08-08 12:15:00+00	0	0	0
6	TOEFL Reading: Sự thật khoa học	luyen_de	2	reading	medium	Một bài đọc khoa học ngắn kèm câu hỏi True / False / Not Given theo văn phong TOEFL.	15	5	60	active	2026-08-08 12:15:00+00	0	0	0
\.


--
-- Data for Name: ai_explanations; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.ai_explanations (id, kind, question_id, chosen_key, content_hash, explanation, model, created_at) FROM stdin;
1	course	2	A	fc88575608eda76979f30618fd14ee7022e217bf4c91405a82b74cc03c1576f1	{"correct_reason":"Trạng từ chỉ tần suất 'every day' cho biết câu này diễn tả một thói quen ở hiện tại, nên ta dùng thì Hiện tại đơn. Với chủ ngữ số ít là 'She', động từ phải được thêm đuôi '-es' thành 'goes'.","mistake_reason":"Bạn chọn 'go' là chưa đúng vì 'go' là dạng nguyên thể, chỉ đi với các chủ ngữ như I, you, we, they trong thì Hiện tại đơn chứ không đi với 'She'.","evidence":"","tip":"Khi thấy các dấu hiệu của thì Hiện tại đơn như 'every day', 'always', 'usually', hãy nhớ kiểm tra kỹ chủ ngữ để chia động từ phù hợp (Chủ ngữ số ít He/She/It + V-s/es).","vocabulary":[{"word":"every day","meaning":"mỗi ngày, hằng ngày"}]}	gemini-3.6-flash	2026-09-18 07:56:58.947043+00
\.


--
-- Data for Name: ai_insights; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.ai_insights (id, user_id, report, profile, model, created_at) FROM stdin;
1	3	{"summary":"Bạn đã đạt 50% tiến độ khóa học IELTS Beginner và xuất sắc đạt điểm tối đa 100% ở bài kiểm tra 'gfcgffg'. Tuy nhiên, do bạn chưa thực hành câu hỏi trắc nghiệm nào (0 câu) và mới chỉ hoàn thành 1 bài viết, các nhận xét dưới đây chỉ mang tính chất sơ bộ. Bạn cần tăng cường thời gian học bài giảng và luyện tập để cải thiện kỹ năng.","strengths":["Đạt điểm tuyệt đối 100% trong bài kiểm tra khóa học 'gfcgffg'.","Hoàn thành 50% tiến độ khóa học IELTS Beginner."],"weaknesses":[{"area":"Kỹ năng Viết (Writing)","evidence":"Điểm trung bình bài viết đã chấm mới đạt 11% trên tổng số 1 bài đã nộp.","advice":"Bạn nên xem lại nhận xét chi tiết của giảng viên trong bài viết đã chấm, học kỹ lại cấu trúc câu và từ vựng cơ bản trong các bài giảng Writing."},{"area":"Tần suất học tập và Luyện tập trắc nghiệm","evidence":"Thời gian xem bài giảng trong 28 ngày qua là 0 phút và số câu hỏi đã làm trên hệ thống là 0 câu.","advice":"Hãy chủ động dành ra ít nhất 15-30 phút mỗi ngày để xem bài giảng video và hoàn thành các bài tập trắc nghiệm trong khóa học."}],"plan":[{"title":"Chặng 1: Ôn tập kỹ năng Viết (Ngày 1 - 2","tasks":["Xem bài giảng Writing 'gfdgfgfgfg' (Tuần 2) trên hệ thống.","Mở lại bài viết đã chấm (11%) để đọc kỹ nhận xét của giảng viên.","Gửi câu hỏi cho giảng viên nếu có phần nhận xét hoặc kiến thức chưa hiểu rõ."]},{"title":"Chặng 2: Luyện tập viết lại (Ngày 3 - 4)","tasks":["Viết lại bài tập Writing dựa trên các góp ý của giảng viên.","Nộp bài viết mới lên hệ thống để chờ chấm điểm."]},{"title":"Chặng 3: Bắt đầu làm bài tập trắc nghiệm","tasks":["Xem các bài giảng video tiếp theo trong khóa IELTS Beginner (dành ít nhất 20 phút/ngày).","Làm các bài luyện tập trắc nghiệm đầu tiên trong khóa học để củng cố kiến thức."]}],"recommendations":[{"type":"lecture","id":2,"title":"gfdgfgfgfg","subtitle":"IELTS Beginner","link":"course-learn.html?id=1&lecture=2","reason":"Bài giảng này giúp bạn củng cố kỹ năng Writing khi điểm bài viết hiện tại của bạn mới đạt 11%."}],"encouragement":"Mọi khởi đầu đều có khó khăn, hãy duy trì thói quen học mỗi ngày một chút để nhanh chóng tiến bộ nhé!"}	{"ngay_tao":"2026-09-17","khoa_hoc":[{"ten":"IELTS Beginner","ky_thi":"IELTS","trinh_do":"Cơ bản","trang_thai":"active","tien_do_phan_tram":50}],"tong_so_cau_da_lam":0,"ti_le_dung_theo_phan":[],"ti_le_dung_theo_dang_cau":[],"ti_le_dung_theo_ky_nang_bai_giang":[],"lan_lam_bai_gan_day":[{"loai":"bai_kiem_tra_khoa_hoc","ten":"gfcgffg","diem":100,"dat":true,"nop_muon":false,"so_ngay_truoc":1}],"cau_sai_gan_day":[],"han_nop":[],"thoi_gian_xem_bai_giang_28_ngay":{"phut":0,"so_ngay_co_hoc":1,"lan_hoc_gan_nhat_cach_ngay":0},"test_xep_loai_gan_nhat":null,"bai_viet_da_cham":{"so_bai":1,"diem_trung_binh_phan_tram":11}}	gemini-3.6-flash	2026-09-17 18:06:08.829965+00
2	3	{"summary":"Bạn đã đạt tiến độ 50% ở khóa học IELTS Beginner và hoàn thành xuất sắc bài kiểm tra khóa học 'gfcgffg' với điểm số 100/100. Tuy nhiên, do số liệu luyện tập hiện tại còn rất ít (mới hoàn thành 0 câu bài tập và có 0 phút xem bài giảng trong 28 ngày qua), những nhận xét dưới đây chỉ mang tính chất sơ bộ. Bạn cần dành nhiều thời gian hơn để làm bài tập và xem bài giảng trên hệ thống.","strengths":["Đạt điểm tối đa 100/100 ở bài kiểm tra khóa học 'gfcgffg' thực hiện 1 ngày trước.","Duy trì tiến độ học tập 50% đối với khóa IELTS Beginner."],"weaknesses":[{"area":"Nền tảng Từ vựng và Ngữ pháp","evidence":"Trong bài test xếp loại gần nhất, bạn chỉ trả lời đúng 1/8 câu Ngữ pháp (12.5%) và 0/7 câu Từ vựng (0%).","advice":"Tập trung xem lại các bài giảng ngữ pháp nền tảng và học từ vựng theo chủ đề mỗi ngày trên hệ thống."},{"area":"Kỹ năng Đọc hiểu và Viết","evidence":"Bài test xếp loại Đọc hiểu chỉ đạt 1/5 câu đúng (20%) và điểm bài viết đã chấm trung bình hiện tại rất thấp, chỉ đạt 11%.","advice":"Dành thời gian xem kỹ video bài giảng Viết, đọc bài mẫu và rèn luyện kỹ năng Đọc hiểu từ các đoạn văn ngắn."},{"area":"Thời gian và tần suất học tập","evidence":"Tổng số câu đã làm là 0 câu và thời gian xem bài giảng trong 28 ngày qua là 0 phút (chỉ có 1 ngày có hoạt động học).","advice":"Lập lịch học cố định 20-30 phút mỗi ngày để tạo thói quen rèn luyện đều đặn trên EngPro."}],"plan":[{"title":"Ngày 1 - 2: Xây dựng nền tảng Từ vựng & ","tasks":["Học từ vựng cơ bản và xem lại các chủ điểm ngữ pháp trọng tâm trong khóa IELTS Beginner.","Làm 10-15 câu bài tập ngữ pháp và từ vựng trên hệ thống để tích lũy dữ liệu học tập.","Gửi thắc mắc cho giảng viên về các cấu trúc ngữ pháp chưa nắm rõ."]},{"title":"Ngày 3 - 4: Tập trung cải thiện kỹ năng ","tasks":["Xem bài giảng 'gfdgfgfgfg' (Bài giảng Writing Tuần 2) để nắm phương pháp làm bài.","Đọc lại nhận xét bài viết đã chấm (đạt 11%) để ghi chú lại các lỗi sai cần tránh.","Làm bài luyện tập Đọc hiểu ngắn trên hệ thống."]},{"title":"Ngày 5 - 7: Tăng tốc luyện tập & Thực hà","tasks":["Làm đề luyện tập tổng hợp để nâng tổng số câu đã làm vượt mốc 20 câu.","Viết và nộp 1 bài viết mới lên hệ thống để giảng viên chấm và nhận xét.","Xem lại toàn bộ các câu làm sai (nếu có) và nhắn tin hỏi giảng viên nếu còn băn khoăn."]}],"recommendations":[{"type":"lecture","id":2,"title":"gfdgfgfgfg","subtitle":"IELTS Beginner","link":"course-learn.html?id=1&lecture=2","reason":"Bài giảng kỹ năng Writing thuộc Tuần 2 giúp bạn cải thiện điểm bài viết hiện đang ở mức thấp (11%)."}],"encouragement":"Hãy bắt đầu đặt ra mục tiêu học tập nhỏ mỗi ngày, sự kiên trì và đều đặn sẽ giúp bạn bứt phá band điểm IELTS nhanh chóng!"}	{"ngay_tao":"2026-09-17","khoa_hoc":[{"ten":"IELTS Beginner","ky_thi":"IELTS","trinh_do":"Cơ bản","trang_thai":"active","tien_do_phan_tram":50}],"tong_so_cau_da_lam":0,"ti_le_dung_theo_phan":[],"ti_le_dung_theo_dang_cau":[],"ti_le_dung_theo_ky_nang_bai_giang":[],"lan_lam_bai_gan_day":[{"loai":"bai_kiem_tra_khoa_hoc","ten":"gfcgffg","diem":100,"dat":true,"nop_muon":false,"so_ngay_truoc":1}],"cau_sai_gan_day":[],"han_nop":[],"thoi_gian_xem_bai_giang_28_ngay":{"phut":0,"so_ngay_co_hoc":1,"lan_hoc_gan_nhat_cach_ngay":0},"test_xep_loai_gan_nhat":{"ky_thi":"IELTS","band":"4.5 – 5.5","trinh_do":"Cơ bản","ky_nang":[{"cat":"Ngữ pháp","correct":1,"total":8},{"cat":"Từ vựng","correct":0,"total":7},{"cat":"Đọc hiểu","correct":1,"total":5}]},"bai_viet_da_cham":{"so_bai":1,"diem_trung_binh_phan_tram":11}}	gemini-3.6-flash	2026-09-17 18:08:16.812067+00
3	3	{"summary":"Bạn mới tham gia khóa học IELTS Beginner (tiến độ 50%) nhưng dữ liệu luyện tập hiện tại còn rất ít khi chưa hoàn thành câu hỏi tự luyện nào (0 câu). Kết quả kiểm tra gần đây rất tích cực với bài kiểm tra \\"gfcgffg\\" đạt 100 điểm, tuy nhiên bài test xếp loại cho thấy nền tảng Từ vựng và Ngữ pháp còn yếu. Vì dữ liệu luyện tập thực tế chưa nhiều (dưới 20 câu), các nhận xét dưới đây mang tính sơ bộ để giúp bạn định hướng học tập.","strengths":["Hoàn thành xuất sắc bài kiểm tra khóa học gần nhất cách đây 1 ngày với điểm số tối đa 100/100.","Đã hoàn thành 50% tiến độ khóa học IELTS Beginner."],"weaknesses":[{"area":"Từ vựng và Ngữ pháp nền tảng","evidence":"Trong bài test xếp loại IELTS, bạn chỉ đúng 0/7 câu Từ vựng và 1/8 câu Ngữ pháp.","advice":"Tập trung xem kỹ các bài giảng lý thuyết cơ bản và ghi chú từ vựng theo chủ đề để củng cố nền tảng."},{"area":"Kỹ năng Viết (Writing)","evidence":"Bài viết đã chấm gần đây chỉ đạt trung bình 11%.","advice":"Đọc lại phản hồi chi tiết từ giảng viên đối với bài viết cũ, chủ động đặt câu hỏi cho giảng viên để hiểu rõ các lỗi sai về cấu trúc câu."},{"area":"Thời lượng và thói quen học tập","evidence":"Thời gian xem bài giảng trong 28 ngày qua là 0 phút và chưa tích lũy được câu luyện tập nào.","advice":"Xây dựng thói quen truy cập hệ thống mỗi ngày từ 15-30 phút để xem bài giảng và làm bài tập."}],"plan":[{"title":"Ngày 1-2: Ôn tập nền tảng và bài giảng","tasks":["Dành 30 phút xem các bài giảng cơ bản trong khóa IELTS Beginner","Luyện tập các bài tập từ vựng và ngữ pháp đầu tiên trên hệ thống","Ôn lại kiến thức từ bài kiểm tra đã đạt 100 điểm"]},{"title":"Ngày 3-4: Tăng cường kỹ năng Viết","tasks":["Xem bài giảng Writing Tuần 2 (ID: 2)","Đọc lại bài viết đã được chấm 11% và gửi câu hỏi thắc mắc cho giảng viên nếu chưa rõ cách sửa","Tập viết lại các câu đơn giản theo hướng dẫn trong bài giảng"]},{"title":"Ngày 5-7: Tăng cường làm bài tập tự luyện","tasks":["Hoàn thành tối thiểu 20 câu bài tập tự luyện trên hệ thống ở kỹ năng Đọc và Ngữ pháp","Ôn tập lại các câu làm sai trong quá trình luyện tập","Xem lại tiến độ học tập tuần để chuẩn bị cho tuần tiếp theo"]}],"recommendations":[{"type":"lecture","id":2,"title":"gfdgfgfgfg","subtitle":"IELTS Beginner","link":"course-learn.html?id=1&lecture=2","reason":"Bài giảng Writing Tuần 2 giúp bạn cải thiện kỹ năng viết sau bài làm đạt 11%."}],"encouragement":"Hãy bắt đầu tạo thói quen học mỗi ngày một ít, sự kiên trì sẽ giúp bạn nhanh chóng cải thiện điểm số!"}	{"ngay_tao":"2026-09-17","khoa_hoc":[{"ten":"IELTS Beginner","ky_thi":"IELTS","trinh_do":"Cơ bản","trang_thai":"active","tien_do_phan_tram":50}],"tong_so_cau_da_lam":0,"ti_le_dung_theo_phan":[],"ti_le_dung_theo_dang_cau":[],"ti_le_dung_theo_ky_nang_bai_giang":[],"lan_lam_bai_gan_day":[{"loai":"bai_kiem_tra_khoa_hoc","ten":"gfcgffg","diem":100,"dat":true,"nop_muon":false,"so_ngay_truoc":1}],"cau_sai_gan_day":[],"han_nop":[],"thoi_gian_xem_bai_giang_28_ngay":{"phut":0,"so_ngay_co_hoc":1,"lan_hoc_gan_nhat_cach_ngay":0},"test_xep_loai_gan_nhat":{"ky_thi":"IELTS","band":"4.5 – 5.5","trinh_do":"Cơ bản","ky_nang":[{"cat":"Ngữ pháp","correct":1,"total":8},{"cat":"Từ vựng","correct":0,"total":7},{"cat":"Đọc hiểu","correct":1,"total":5}]},"bai_viet_da_cham":{"so_bai":1,"diem_trung_binh_phan_tram":11}}	gemini-3.6-flash	2026-09-17 18:09:24.847164+00
\.


--
-- Data for Name: ai_usage; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.ai_usage (id, user_id, feature, status, model, input_tokens, output_tokens, error_code, created_at, guard) FROM stdin;
1	3	writing	ok	gemini-3.6-flash	487	765	\N	2026-09-17 18:05:28.176768+00	\N
2	3	insights	ok	gemini-3.6-flash	664	743	\N	2026-09-17 18:06:08.819714+00	\N
3	3	insights	ok	gemini-3.6-flash	736	969	\N	2026-09-17 18:08:16.796995+00	\N
4	3	insights	ok	gemini-3.6-flash	736	867	\N	2026-09-17 18:09:24.823437+00	\N
5	3	ask	ok	gemini-3.6-flash	375	239	\N	2026-09-17 18:20:42.301144+00	\N
6	3	ask	ok	gemini-3.6-flash	369	134	\N	2026-09-17 18:20:56.529353+00	\N
7	3	ask	ok	gemini-3.6-flash	372	211	\N	2026-09-17 18:22:29.741336+00	\N
8	3	ask	ok	gemini-3.6-flash	399	249	\N	2026-09-17 18:22:55.324346+00	\N
9	3	ask	ok	gemini-3.6-flash	368	252	\N	2026-09-18 06:18:04.795442+00	\N
10	3	ask	ok	gemini-3.6-flash	599	257	\N	2026-09-18 06:27:50.108826+00	answer
11	3	ask	error	gemini-3.6-flash	\N	\N	quota	2026-09-18 06:27:54.248963+00	do_work
12	3	ask	error	gemini-3.6-flash	\N	\N	quota	2026-09-18 06:27:55.846017+00	\N
13	3	ask	ok	gemini-3.6-flash	596	286	\N	2026-09-18 06:29:44.531437+00	do_work
14	3	ask	ok	gemini-3.6-flash	516	271	\N	2026-09-18 06:31:04.860688+00	\N
15	3	ask	error	gemini-3.6-flash	\N	\N	quota	2026-09-18 06:34:22.388262+00	\N
16	3	ask	ok	gemini-3.1-flash-lite	513	210	\N	2026-09-18 06:40:42.979656+00	\N
17	3	ask	ok	gemini-3.1-flash-lite	513	254	\N	2026-09-18 06:40:47.735132+00	\N
18	3	ask	ok	gemini-3.1-flash-lite	513	283	\N	2026-09-18 06:40:51.635046+00	\N
19	3	ask	ok	gemini-3.1-flash-lite	509	233	\N	2026-09-18 06:45:57.561565+00	\N
20	3	ask	ok	gemini-3.1-flash-lite	509	263	\N	2026-09-18 06:46:21.645982+00	\N
21	3	ask	ok	gemini-3.1-flash-lite	554	257	\N	2026-09-18 06:46:28.779518+00	\N
22	3	writing	ok	gemini-3.6-flash	446	978	\N	2026-09-18 07:37:32.666152+00	\N
23	3	ask	ok	gemini-3.6-flash	656	144	\N	2026-09-18 07:55:21.023785+00	\N
24	3	ask	ok	gemini-3.6-flash	902	252	\N	2026-09-18 07:56:05.076615+00	\N
25	3	explain	ok	gemini-3.6-flash	306	223	\N	2026-09-18 07:56:58.932946+00	\N
26	3	ask	ok	gemini-3.6-flash	692	230	\N	2026-09-18 07:57:25.950937+00	\N
27	3	ask	ok	gemini-3.6-flash	692	238	\N	2026-09-18 07:58:53.763188+00	\N
28	3	ask	ok	gemini-3.6-flash	876	302	\N	2026-09-18 08:08:09.168903+00	\N
29	3	writing	ok	gemini-3.6-flash	725	938	\N	2026-09-18 08:19:08.148168+00	\N
30	3	ask	ok	gemini-3.6-flash	973	254	\N	2026-09-18 19:27:37.725768+00	\N
31	3	ask	ok	gemini-3.6-flash	641	273	\N	2026-09-19 14:12:25.81759+00	\N
32	3	ask	ok	gemini-3.6-flash	1046	183	\N	2026-09-25 01:42:37.209783+00	\N
33	3	ask	ok	gemini-3.6-flash	948	233	\N	2026-09-25 01:43:14.700397+00	\N
34	3	ask	ok	gemini-3.1-flash-lite	639	236	\N	2026-10-09 06:39:17.785075+00	\N
35	3	ask	ok	gemini-3.1-flash-lite	643	213	\N	2026-10-09 07:08:45.344955+00	\N
36	3	ask	ok	gemini-3.6-flash	639	282	\N	2026-10-11 02:26:26.643423+00	\N
37	3	ask	ok	gemini-3.6-flash	643	104	\N	2026-10-11 02:26:29.656155+00	\N
38	3	ask	ok	gemini-3.6-flash	643	64	\N	2026-10-11 02:35:51.335888+00	\N
39	3	ask	ok	gemini-3.6-flash	643	109	\N	2026-10-19 17:00:55.325149+00	\N
40	3	ask	ok	gemini-3.6-flash	643	63	\N	2026-10-19 21:20:42.937676+00	\N
\.


--
-- Data for Name: categories; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.categories (id, name, type, description, created_at) FROM stdin;
1	IELTS Mastery	IELTS	Luyện đủ 4 kỹ năng Nghe, Đọc, Viết, Nói. Lộ trình theo band điểm từ 4.5 đến 8.0+.	2026-09-16 15:52:43.573537+00
2	TOEFL iBT Academic	TOEFL	Chinh phục TOEFL iBT với lộ trình theo dải điểm từ 60 đến 110+. Phù hợp du học Mỹ, Canada.	2026-09-16 15:52:43.573537+00
3	TOEIC Professional	TOEIC	Nắm vững TOEIC Listening & Reading. Lộ trình từ 450 đến 900+, phù hợp môi trường công sở.	2026-09-16 15:52:43.573537+00
\.


--
-- Data for Name: contact_messages; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.contact_messages (id, user_id, name, email, topic, message, status, handled_at, created_at) FROM stdin;
1	3	Danh	danh@gmail.com	account	hiiiiiiiiiiiiii	new	\N	2026-09-18 15:16:05.307592+00
\.


--
-- Data for Name: contact_replies; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.contact_replies (id, message_id, user_id, is_staff, content, created_at) FROM stdin;
1	1	3	0	hbgfhgfhfghfghfghfgh	2026-09-18 15:27:17.298263+00
2	1	3	0	dsàdsv sdf dsf rhgẻ gẻg	2026-09-18 15:27:21.085518+00
3	1	3	0	ềhtrhtrjnty tư3 tưegdg	2026-09-18 15:27:24.546607+00
\.


--
-- Data for Name: course_reviews; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.course_reviews (id, course_id, user_id, rating, comment, teacher_reply, replied_at, hidden, created_at, updated_at) FROM stdin;
1	1	3	5	oke	\N	\N	0	2026-09-18 06:20:18.983452+00	2026-09-18 06:20:18.983452+00
\.


--
-- Data for Name: courses; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.courses (id, category_id, teacher_id, title, band_from, band_to, level, description, thumbnail, price, status, reject_reason, created_at, updated_at, due_weekday, due_time, objectives, submitted_at, reviewed_at, published_at) FROM stdin;
1	1	2	IELTS Beginner			Cơ bản	Dành cho người mới	\N	1000000	active	\N	2026-09-16 15:56:26.066723+00	2026-09-17 12:44:46.519187+00	\N	\N	\N	\N	\N	2026-09-16 15:56:26.066723+00
2	1	2	ilét cho người đã có sẵn nền tảng và sẵn sàng để học	6.5	7.5	Trung cấp	bvbv vbvbvbvb. dsf sdf dsf dsf dsf dsf sdfdsf sdf sdf	\N	120000	active	\N	2026-09-19 14:46:37.401971+00	2026-09-19 14:49:11.626668+00	\N	\N	dfg dgdf gdfg dfg dfg dfgd fgdfg df	2026-09-19 14:48:48.283123+00	2026-09-19 14:49:11.626668+00	2026-09-19 14:49:11.626668+00
3	1	2	IELTS Foundation 4.0 – 5.5	4.0	5.5	Cơ bản	Khóa nền tảng cho người mới bắt đầu luyện IELTS: củng cố ngữ pháp cốt lõi, làm quen cấu trúc đề thi và luyện phản xạ bốn kỹ năng qua các chủ đề quen thuộc hằng ngày.	\N	1490000	active	\N	2026-07-29 12:25:00+00	2026-08-03 12:50:00+00	7	20:00:00	Nắm chắc thì hiện tại đơn và cách chia động từ\nTự tin trả lời IELTS Speaking Part 1 về thói quen, sở thích\nViết câu đúng ngữ pháp khi nêu sự thật, quan điểm trong Writing Task 2	2026-08-02 12:57:00+00	2026-08-03 12:50:00+00	2026-08-03 12:50:00+00
4	1	2	IELTS Intensive 5.5 – 6.5	5.5	6.5	Trung cấp	Khóa tăng tốc cho học viên đã có nền tảng: sửa các lỗi ngữ pháp làm mất điểm, luyện mô tả quy trình trong Writing Task 1 và đọc hiểu dạng True / False / Not Given.	\N	2490000	active	\N	2026-08-06 12:29:00+00	2026-08-11 12:54:00+00	7	20:00:00	Loại bỏ lỗi chia động từ thường gặp ở band 5.5\nMô tả quy trình và số liệu bằng thì hiện tại đơn\nLàm đúng dạng True / False / Not Given trong Reading	2026-08-10 12:01:00+00	2026-08-11 12:54:00+00	2026-08-11 12:54:00+00
5	3	11	TOEIC 450+ cho người mới bắt đầu	250	450	Cơ bản	Lộ trình TOEIC từ con số 0: nắm ngữ pháp nền tảng, làm quen các Part trong đề Listening & Reading và luyện mẹo chọn đáp án nhanh cho người đi làm bận rộn.	\N	990000	active	\N	2026-07-24 12:00:00+00	2026-09-22 15:29:21.422743+00	7	20:00:00	Phân biệt động từ to be và động từ thường ở thì hiện tại đơn\nLàm đúng các câu chia động từ trong Part 5\nNghe và trả lời câu hỏi Do / Does trong Part 2	2026-07-28 12:32:00+00	2026-07-29 12:25:00+00	2026-07-29 12:25:00+00
6	3	11	TOEIC 650+ Listening & Reading	450	650	Trung cấp	Khóa luyện đề cho mục tiêu 650+: tập trung Part 3, Part 5 và Part 7 với ngữ cảnh công sở, email, thông báo và lịch trình làm việc thường gặp trong đề thi.	\N	1690000	active	\N	2026-08-13 12:40:00+00	2026-09-22 15:29:21.422743+00	7	20:00:00	Nắm quy tắc hòa hợp chủ ngữ và động từ\nĐọc nhanh thông báo, lịch trình trong Part 7\nNghe hiểu hội thoại về công việc hằng ngày trong Part 3	2026-08-17 12:12:00+00	2026-08-18 12:05:00+00	2026-08-18 12:05:00+00
7	2	11	TOEFL iBT Starter 60+	40	60	Cơ bản	Khóa khởi động TOEFL iBT cho học sinh chuẩn bị du học: làm quen văn phong học thuật, đọc hiểu bài khoa học và viết đoạn thảo luận Academic Discussion.	\N	1990000	active	\N	2026-08-20 12:51:00+00	2026-09-22 15:29:21.422743+00	7	20:00:00	Dùng hiện tại đơn đúng văn phong học thuật\nĐọc hiểu bài đọc về sự thật khoa học\nViết đoạn nêu quan điểm rõ ràng cho Academic Discussion	2026-08-24 12:23:00+00	2026-08-25 12:16:00+00	2026-08-25 12:16:00+00
\.


--
-- Data for Name: email_reminders; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.email_reminders (id, user_id, dedupe_key, sent_at) FROM stdin;
\.


--
-- Data for Name: enrollments; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.enrollments (id, user_id, course_id, progress_percent, status, enrolled_at, activated_at, price) FROM stdin;
1	3	1	100	active	2026-09-16 16:01:05.208936+00	2026-09-16 16:01:05.208936+00	1000000
2	3	2	0	pending	2026-09-19 14:49:32.317887+00	\N	120000
11	3	4	0	active	2026-09-22 15:20:13.674613+00	2026-09-22 15:20:32.104748+00	2490000
\.


--
-- Data for Name: feedback; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.feedback (id, user_id, course_id, lecture_id, message, reply, replied_by, replied_at, created_at) FROM stdin;
\.


--
-- Data for Name: learning_days; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.learning_days (user_id, day, video_seconds) FROM stdin;
3	2026-09-18	2
3	2026-10-20	1
\.


--
-- Data for Name: lecture_answers; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.lecture_answers (id, question_id, user_id, content, is_teacher, created_at) FROM stdin;
1	1	2	fdỳghgfvccx vcv	1	2026-09-17 17:21:58.035065+00
\.


--
-- Data for Name: lecture_progress; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.lecture_progress (id, user_id, lecture_id, completed, watched_at, watched_ranges, watched_seconds, last_position, last_watched_at) FROM stdin;
5	3	2	1	2026-09-18 07:56:22.126134+00	[[0,2]]	2	2	2026-09-17 17:21:30.64416+00
1	3	1	1	2026-09-16 16:02:40.331855+00	[[0,2]]	2	0	2026-10-19 17:01:54.344512+00
21	3	7	0	\N	[[0,1]]	1	0	2026-10-19 17:05:01.029535+00
\.


--
-- Data for Name: lecture_questions; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.lecture_questions (id, lecture_id, course_id, user_id, content, video_time, status, created_at, updated_at) FROM stdin;
1	2	1	3	gdfgfdgdfgfdgfdg	\N	answered	2026-09-17 17:21:34.951942+00	2026-09-17 17:21:58.051384+00
\.


--
-- Data for Name: lectures; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.lectures (id, course_id, title, skill, video_url, video_path, video_size, video_duration, duration_minutes, description, order_num, created_at, week_number) FROM stdin;
14	6	TOEIC Part 7: đọc thông báo và lịch trình	Reading	\N	lec14_1790088831006_e3c9o0n0dja.mp4	645477	\N	1	Bài 2 của khóa TOEIC 650+ Listening & Reading. Xem video, đọc tài liệu đính kèm rồi làm bài kiểm tra cuối bài.	2	2026-08-15 12:26:00+00	1
2	1	gfdgfgfgfg	Writing	\N	lec2_1789613123354_a1wzqkmp97u.mp4	645477	2	1	\N	0	2026-09-17 02:45:23.31973+00	2
3	2	a	Reading	\N	lec3_1789829218467_zbyu1gtdtmc.mp4	645477	2	1	\N	0	2026-09-19 14:46:58.438648+00	1
15	6	TOEIC Part 3: hội thoại về công việc hằng ngày	Listening	\N	lec15_1790088831009_c6x1qpki36a.mp4	645477	\N	1	Bài 3 của khóa TOEIC 650+ Listening & Reading. Xem video, đọc tài liệu đính kèm rồi làm bài kiểm tra cuối bài.	3	2026-08-15 12:26:00+00	2
1	1	fsdfsdfsfsdf	Listening	\N	lec1_1789574451423_pjtlxxi9v1b.mp4	645477	2	1	\N	0	2026-09-16 16:00:51.360462+00	1
4	3	Thì hiện tại đơn: định nghĩa và công thức	Grammar	\N	lec4_1790088830915_8figqj7r0xn.mp4	645477	\N	1	Bài 1 của khóa IELTS Foundation 4.0 – 5.5. Xem video, đọc tài liệu đính kèm rồi làm bài kiểm tra cuối bài.	1	2026-07-31 12:11:00+00	1
5	3	Hiện tại đơn trong IELTS Speaking Part 1: nói về thói quen	Speaking	\N	lec5_1790088830932_byc4cq2363o.mp4	645477	\N	1	Bài 2 của khóa IELTS Foundation 4.0 – 5.5. Xem video, đọc tài liệu đính kèm rồi làm bài kiểm tra cuối bài.	2	2026-07-31 12:11:00+00	1
6	3	Viết về sự thật hiển nhiên trong Writing Task 2	Writing	\N	lec6_1790088830940_lt3943had8i.mp4	645477	\N	1	Bài 3 của khóa IELTS Foundation 4.0 – 5.5. Xem video, đọc tài liệu đính kèm rồi làm bài kiểm tra cuối bài.	3	2026-07-31 12:11:00+00	2
8	4	Mô tả quy trình bằng hiện tại đơn trong Writing Task 1	Writing	\N	lec8_1790088830956_rt0ti3l00v.mp4	645477	\N	1	Bài 2 của khóa IELTS Intensive 5.5 – 6.5. Xem video, đọc tài liệu đính kèm rồi làm bài kiểm tra cuối bài.	2	2026-08-08 12:15:00+00	1
9	4	Reading: nhận diện thói quen và sự thật trong bài đọc	Reading	\N	lec9_1790088830962_yaqhp1jm3pq.mp4	645477	\N	1	Bài 3 của khóa IELTS Intensive 5.5 – 6.5. Xem video, đọc tài liệu đính kèm rồi làm bài kiểm tra cuối bài.	3	2026-08-08 12:15:00+00	2
10	5	Hiện tại đơn: động từ to be và động từ thường	Grammar	\N	lec10_1790088830971_n2zayigm2fq.mp4	645477	\N	1	Bài 1 của khóa TOEIC 450+ cho người mới bắt đầu. Xem video, đọc tài liệu đính kèm rồi làm bài kiểm tra cuối bài.	1	2026-07-26 12:46:00+00	1
11	5	TOEIC Part 5: chọn dạng đúng của động từ	Grammar	\N	lec11_1790088830993_3gch1f6qqy8.mp4	645477	\N	1	Bài 2 của khóa TOEIC 450+ cho người mới bắt đầu. Xem video, đọc tài liệu đính kèm rồi làm bài kiểm tra cuối bài.	2	2026-07-26 12:46:00+00	1
12	5	TOEIC Part 2: câu hỏi Do / Does và cách trả lời	Listening	\N	lec12_1790088830998_f41hz11lwwj.mp4	645477	\N	1	Bài 3 của khóa TOEIC 450+ cho người mới bắt đầu. Xem video, đọc tài liệu đính kèm rồi làm bài kiểm tra cuối bài.	3	2026-07-26 12:46:00+00	2
13	6	Hòa hợp chủ ngữ và động từ ở thì hiện tại đơn	Grammar	\N	lec13_1790088831002_i4ug5yls7pi.mp4	645477	\N	1	Bài 1 của khóa TOEIC 650+ Listening & Reading. Xem video, đọc tài liệu đính kèm rồi làm bài kiểm tra cuối bài.	1	2026-08-15 12:26:00+00	1
7	4	Ôn nhanh hiện tại đơn và lỗi chia động từ thường gặp	Grammar	\N	lec7_1790088830948_phlpba0oj4m.mp4	645477	2	1	Bài 1 của khóa IELTS Intensive 5.5 – 6.5. Xem video, đọc tài liệu đính kèm rồi làm bài kiểm tra cuối bài.	1	2026-08-08 12:15:00+00	1
16	7	Hiện tại đơn trong văn phong học thuật	Grammar	\N	lec16_1790088831015_lmtxppaoys9.mp4	645477	\N	1	Bài 1 của khóa TOEFL iBT Starter 60+. Xem video, đọc tài liệu đính kèm rồi làm bài kiểm tra cuối bài.	1	2026-08-22 12:37:00+00	1
17	7	Academic Discussion: nêu quan điểm bằng hiện tại đơn	Writing	\N	lec17_1790088831020_1mltikbw8kx.mp4	645477	\N	1	Bài 2 của khóa TOEFL iBT Starter 60+. Xem video, đọc tài liệu đính kèm rồi làm bài kiểm tra cuối bài.	2	2026-08-22 12:37:00+00	1
18	7	TOEFL Reading: sự thật khoa học và thì hiện tại đơn	Reading	\N	lec18_1790088831025_osgeul0fgl9.mp4	645477	\N	1	Bài 3 của khóa TOEFL iBT Starter 60+. Xem video, đọc tài liệu đính kèm rồi làm bài kiểm tra cuối bài.	3	2026-08-22 12:37:00+00	2
\.


--
-- Data for Name: materials; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.materials (id, course_id, lecture_id, teacher_id, filename, filepath, filesize, filetype, description, created_at, text_content) FROM stdin;
11	5	10	11	Hiện tại đơn là gì.docx	uploads/materials/1790088830987_uflljlbc0j.docx	15252	application/vnd.openxmlformats-officedocument.wordprocessingml.document	\N	2026-07-26 12:46:00+00	\N
12	5	11	11	Hiện tại đơn là gì.docx	uploads/materials/1790088830994_utmkzu45rrd.docx	15252	application/vnd.openxmlformats-officedocument.wordprocessingml.document	\N	2026-07-26 12:46:00+00	\N
3	1	2	2	Hiện tại đơn là gì.docx	uploads/materials/1789718063020_al4q5cmy5c7.docx	15252	application/vnd.openxmlformats-officedocument.wordprocessingml.document	dfdfdf	2026-09-18 07:54:23.021259+00	Hiện tại đơn là gì?\n\nĐịnh nghĩa: Hiện tại đơn là thì được sử dụng để diễn tả một thói quen/hành động lặp đi lặp lại trong hiện tại hoặc chân lý, điều hiển nhiên.\n\nĐây là dạng thì đơn giản nhất nhưng là nền tảng để các bạn học các thì khác. Vì thế, các bạn cần chú ý thực hành đầy đủ để ghi nhớ bài học nữa nhé!\n\nI. Công thức hiện tại đơn\n\n1. Câu khẳng định\n\nST Động từ tobe Động từ thường\n\nCông thức \n\nS + am/ is/ are+ N/ Adj\n\n- I + am\n\n- He/ She/ It/ Danh từ số ít/ Danh từ không đếm được + is\n\n- You/ We/ They/ Danh từ số nhiều + are\n\nS + V(s/es)\n\n- I/ We/ You/ They/ Danh từ số nhiều + V(nguyên thể)\n\n- He/ She/ It/ Danh từ số ít/ Danh từ không đếm được + V(s/es)
4	2	3	2	Hiện tại đơn là gì.docx	uploads/materials/1789829233826_r7ziv9ct6od.docx	15252	application/vnd.openxmlformats-officedocument.wordprocessingml.document	\N	2026-09-19 14:47:13.832686+00	Hiện tại đơn là gì?\n\nĐịnh nghĩa: Hiện tại đơn là thì được sử dụng để diễn tả một thói quen/hành động lặp đi lặp lại trong hiện tại hoặc chân lý, điều hiển nhiên.\n\nĐây là dạng thì đơn giản nhất nhưng là nền tảng để các bạn học các thì khác. Vì thế, các bạn cần chú ý thực hành đầy đủ để ghi nhớ bài học nữa nhé!\n\nI. Công thức hiện tại đơn\n\n1. Câu khẳng định\n\nST Động từ tobe Động từ thường\n\nCông thức \n\nS + am/ is/ are+ N/ Adj\n\n- I + am\n\n- He/ She/ It/ Danh từ số ít/ Danh từ không đếm được + is\n\n- You/ We/ They/ Danh từ số nhiều + are\n\nS + V(s/es)\n\n- I/ We/ You/ They/ Danh từ số nhiều + V(nguyên thể)\n\n- He/ She/ It/ Danh từ số ít/ Danh từ không đếm được + V(s/es)
5	3	4	2	Hiện tại đơn là gì.docx	uploads/materials/1790088830922_z4sp2bthhzk.docx	15252	application/vnd.openxmlformats-officedocument.wordprocessingml.document	\N	2026-07-31 12:11:00+00	\N
6	3	5	2	Hiện tại đơn là gì.docx	uploads/materials/1790088830934_biuj6y8jiv.docx	15252	application/vnd.openxmlformats-officedocument.wordprocessingml.document	\N	2026-07-31 12:11:00+00	\N
7	3	6	2	Hiện tại đơn là gì.docx	uploads/materials/1790088830941_1t8fpjn69sb.docx	15252	application/vnd.openxmlformats-officedocument.wordprocessingml.document	\N	2026-07-31 12:11:00+00	\N
9	4	8	2	Hiện tại đơn là gì.docx	uploads/materials/1790088830957_1eq9x9ubfcv.docx	15252	application/vnd.openxmlformats-officedocument.wordprocessingml.document	\N	2026-08-08 12:15:00+00	\N
10	4	9	2	Hiện tại đơn là gì.docx	uploads/materials/1790088830963_510dyiv5f9m.docx	15252	application/vnd.openxmlformats-officedocument.wordprocessingml.document	\N	2026-08-08 12:15:00+00	\N
13	5	12	11	Hiện tại đơn là gì.docx	uploads/materials/1790088830999_ieohp4zcsxh.docx	15252	application/vnd.openxmlformats-officedocument.wordprocessingml.document	\N	2026-07-26 12:46:00+00	\N
14	6	13	11	Hiện tại đơn là gì.docx	uploads/materials/1790088831003_q4sr500d5y.docx	15252	application/vnd.openxmlformats-officedocument.wordprocessingml.document	\N	2026-08-15 12:26:00+00	\N
15	6	14	11	Hiện tại đơn là gì.docx	uploads/materials/1790088831006_vsyjgwltp6.docx	15252	application/vnd.openxmlformats-officedocument.wordprocessingml.document	\N	2026-08-15 12:26:00+00	\N
16	6	15	11	Hiện tại đơn là gì.docx	uploads/materials/1790088831010_ke2xnnpnhvq.docx	15252	application/vnd.openxmlformats-officedocument.wordprocessingml.document	\N	2026-08-15 12:26:00+00	\N
8	4	7	2	Hiện tại đơn là gì.docx	uploads/materials/1790088830949_30g99f9l1mx.docx	15252	application/vnd.openxmlformats-officedocument.wordprocessingml.document	\N	2026-08-08 12:15:00+00	Hiện tại đơn là gì?\n\nĐịnh nghĩa: Hiện tại đơn là thì được sử dụng để diễn tả một thói quen/hành động lặp đi lặp lại trong hiện tại hoặc chân lý, điều hiển nhiên.\n\nĐây là dạng thì đơn giản nhất nhưng là nền tảng để các bạn học các thì khác. Vì thế, các bạn cần chú ý thực hành đầy đủ để ghi nhớ bài học nữa nhé!\n\nI. Công thức hiện tại đơn\n\n1. Câu khẳng định\n\nST Động từ tobe Động từ thường\n\nCông thức \n\nS + am/ is/ are+ N/ Adj\n\n- I + am\n\n- He/ She/ It/ Danh từ số ít/ Danh từ không đếm được + is\n\n- You/ We/ They/ Danh từ số nhiều + are\n\nS + V(s/es)\n\n- I/ We/ You/ They/ Danh từ số nhiều + V(nguyên thể)\n\n- He/ She/ It/ Danh từ số ít/ Danh từ không đếm được + V(s/es)
17	7	16	11	Hiện tại đơn là gì.docx	uploads/materials/1790088831017_oc4xsy5i0lb.docx	15252	application/vnd.openxmlformats-officedocument.wordprocessingml.document	\N	2026-08-22 12:37:00+00	\N
18	7	17	11	Hiện tại đơn là gì.docx	uploads/materials/1790088831021_4lj2nx6szch.docx	15252	application/vnd.openxmlformats-officedocument.wordprocessingml.document	\N	2026-08-22 12:37:00+00	\N
19	7	18	11	Hiện tại đơn là gì.docx	uploads/materials/1790088831025_f5wpke06hyh.docx	15252	application/vnd.openxmlformats-officedocument.wordprocessingml.document	\N	2026-08-22 12:37:00+00	\N
\.


--
-- Data for Name: notifications; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.notifications (id, user_id, type, title, body, link, dedupe_key, read_at, created_at) FROM stdin;
1	3	teacher_feedback	Giảng viên Hoàng đã nhận xét bài "fsdfsdfsfsdf"	cfdgdfgfdgdfgdfgdfg	course-learn.html?id=1&lecture=1	\N	2026-09-17 17:21:13.712422+00	2026-09-17 03:06:04.226432+00
2	2	qa_question	Câu hỏi mới ở bài gfdgfgfgfg	Danh: gdfgfdgdfgfdgfdg	dashboard-gv.html#qa-1	\N	2026-09-17 17:21:49.384764+00	2026-09-17 17:21:34.965282+00
3	3	qa_answer	Giảng viên đã trả lời câu hỏi của bạn	Bài gfdgfgfgfg: fdỳghgfvccx vcv	course-learn.html?id=1&lecture=2#qa-1	\N	2026-09-17 18:04:01.057928+00	2026-09-17 17:21:58.0654+00
4	2	course_review	Danh đánh giá 5 sao khóa "IELTS Beginner"	oke	course-detail.html?id=1#reviews	course_review:1	\N	2026-09-18 06:20:19.038999+00
5	2	ai_answer_request	Danh đang nhờ trợ lý AI làm bài hộ	Hôm nay học viên đã 3 lần hỏi đáp án hoặc nhờ làm hộ bài ở khóa "IELTS Beginner". Trợ lý chỉ hướng dẫn cách làm, không đưa đáp án.	dashboard-gv.html#students	ai_answer_request:1:3:2026-09-18	\N	2026-09-18 06:29:44.544763+00
7	2	student_finished	Danh đã học xong khóa "IELTS Beginner"	Học viên đã hoàn thành mọi bài giảng và bài kiểm tra. Kiểm tra kết quả rồi xác nhận hoàn thành cho học viên.	dashboard-gv.html#students	student_finished:1	\N	2026-09-18 07:56:22.143903+00
9	1	contact_followup	Danh hỏi thêm trong tin nhắn liên hệ	hbgfhgfhfghfghfghfgh	dashboard-admin.html#contact	contact_followup:1:1789745237327	\N	2026-09-18 15:27:17.329854+00
10	1	contact_followup	Danh hỏi thêm trong tin nhắn liên hệ	dsàdsv sdf dsf rhgẻ gẻg	dashboard-admin.html#contact	contact_followup:1:1789745241110	\N	2026-09-18 15:27:21.113497+00
11	1	contact_followup	Danh hỏi thêm trong tin nhắn liên hệ	ềhtrhtrjnty tư3 tưegdg	dashboard-admin.html#contact	contact_followup:1:1789745244561	\N	2026-09-18 15:27:24.564449+00
12	1	course_submitted	Khóa học chờ duyệt: ilét cho người đã có sẵn nền tảng và sẵn sàng để học	Giảng viên Hoàng gửi khóa học gồm 1 bài giảng, 1 tài liệu và 1 bài kiểm tra.	dashboard-admin.html#approve-2	\N	\N	2026-09-19 14:48:48.291979+00
13	2	course_approved	Khóa học "ilét cho người đã có sẵn nền tảng và sẵn sàng để học" đã được duyệt	Khóa học đã hiển thị trên trang Khóa học, học viên có thể đăng ký ngay.	dashboard-gv.html#course-2	\N	\N	2026-09-19 14:49:11.637832+00
565	3	deadline_overdue	Đã quá hạn: Kiểm tra bài 3: Reading: nhận diện thói quen và sự thật trong bài đọc	Hạn là Chủ nhật, 11/10 lúc 20:00. Bạn vẫn nộp được, bài sẽ được ghi nhận là nộp muộn.	course-learn.html?id=4&lecture=9	deadline_overdue:10:2026-10-11T13:00:00.000Z	2026-10-19 17:03:00.606052+00	2026-10-11 15:36:24.155408+00
39	3	deadline_soon	Sắp đến hạn: Kiểm tra bài 3: Reading: nhận diện thói quen và sự thật trong bài đọc	Khóa IELTS Intensive 5.5 – 6.5 · hạn Chủ nhật, 11/10 lúc 20:00.	course-learn.html?id=4&lecture=9	deadline_soon:10:2026-10-11T13:00:00.000Z	2026-10-19 17:03:00.606052+00	2026-10-11 02:21:44.231643+00
38	3	deadline_overdue	Đã quá hạn: Kiểm tra bài 2: Mô tả quy trình bằng hiện tại đơn trong Writing Task 1	Hạn là Chủ nhật, 04/10 lúc 20:00. Bạn vẫn nộp được, bài sẽ được ghi nhận là nộp muộn.	course-learn.html?id=4&lecture=8	deadline_overdue:9:2026-10-04T13:00:00.000Z	2026-10-19 17:03:00.606052+00	2026-10-11 02:21:44.227399+00
37	3	deadline_overdue	Đã quá hạn: Kiểm tra bài 1: Ôn nhanh hiện tại đơn và lỗi chia động từ thường gặp	Hạn là Chủ nhật, 04/10 lúc 20:00. Bạn vẫn nộp được, bài sẽ được ghi nhận là nộp muộn.	course-learn.html?id=4&lecture=7	deadline_overdue:8:2026-10-04T13:00:00.000Z	2026-10-19 17:03:00.606052+00	2026-10-11 02:21:44.218921+00
36	3	enroll_active	Chào mừng bạn đến với khóa IELTS Intensive 5.5 – 6.5!	Khóa học đã được kích hoạt. Bắt đầu bài học đầu tiên ngay nhé.	course-learn.html?id=4	enroll_active:11	2026-10-19 17:03:00.606052+00	2026-09-22 15:20:32.130172+00
8	3	writing_graded	Đã chấm xong bài viết "1"	Điểm ước tính 8.5/9. Bấm để xem nhận xét và phần sửa lỗi.	writing-task.html?submission=3	writing_graded:3	2026-10-19 17:03:00.606052+00	2026-09-18 08:19:08.162987+00
35	3	enroll_pending	Đã ghi nhận thanh toán khóa IELTS Intensive 5.5 – 6.5	Trung tâm sẽ xác nhận chuyển khoản và kích hoạt khóa học cho bạn trong vòng 24 giờ.	purchases.html	\N	2026-10-19 17:03:00.606052+00	2026-09-22 15:20:13.687308+00
14	3	enroll_pending	Đã ghi nhận thanh toán khóa ilét cho người đã có sẵn nền tảng và sẵn sàng để học	Trung tâm sẽ xác nhận chuyển khoản và kích hoạt khóa học cho bạn trong vòng 24 giờ.	purchases.html	\N	2026-10-19 17:03:00.606052+00	2026-09-19 14:49:32.333194+00
6	3	writing_graded	Đã chấm xong bài viết "Working from home"	Điểm ước tính 3/9. Bấm để xem nhận xét và phần sửa lỗi.	writing-task.html?submission=2	writing_graded:2	2026-10-19 17:03:00.606052+00	2026-09-18 07:37:32.684742+00
\.


--
-- Data for Name: payments; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.payments (id, user_id, course_id, enrollment_id, provider, txn_ref, amount, status, response_code, transaction_no, bank_code, pay_date, created_at, paid_at) FROM stdin;
\.


--
-- Data for Name: placement_results; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.placement_results (id, user_id, exam, correct, total, band, level, skills, answers, created_at) FROM stdin;
1	3	ielts	2	20	4.5 – 5.5	Cơ bản	[{"cat":"Ngữ pháp","correct":1,"total":8},{"cat":"Từ vựng","correct":0,"total":7},{"cat":"Đọc hiểu","correct":1,"total":5}]	{"ielts-1":1,"ielts-2":3,"ielts-3":3,"ielts-4":2,"ielts-5":2,"ielts-6":0,"ielts-7":3,"ielts-8":2,"ielts-9":3,"ielts-10":1,"ielts-11":3,"ielts-12":3,"ielts-13":3,"ielts-14":3,"ielts-15":3,"ielts-16":3,"ielts-17":3,"ielts-18":3,"ielts-19":3,"ielts-20":3}	2026-09-17 18:07:07.665005+00
\.


--
-- Data for Name: questions; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.questions (id, test_id, question_text, option_a, option_b, option_c, option_d, correct_answer, order_num, section_id, question_type, accepted_answers) FROM stdin;
2	3	She ___ to school every day.	go	goes	going	went	B	1	\N	mcq	\N
3	3	They ___ football on Sundays.	plays	playing	play	played	C	2	\N	mcq	\N
4	4	ádsad	a	b	c	d	A	1	\N	mcq	\N
5	5	She ___ to school every day.	go	goes	going	gone	B	1	\N	mcq	\N
6	5	They ___ students at this university.	is	am	are	be	C	2	\N	mcq	\N
7	5	My sister ___ like spicy food.	don't	doesn't	isn't	not	B	3	\N	mcq	\N
8	5	He ___ (watch) TV every evening.	\N	\N	\N	\N	\N	4	\N	fill	["watches"]
9	5	I ___ (be) a student at EngPro.	\N	\N	\N	\N	\N	5	\N	fill	["am"]
10	6	I ___ coffee in the morning.	doesn't drink	don't drink	not drink	am not drink	B	1	\N	mcq	\N
11	6	My brother ___ football on Sundays.	play	plays	playing	is play	B	2	\N	mcq	\N
12	6	How often ___ you check your email?	do	does	are	is	A	3	\N	mcq	\N
13	6	She ___ (study) English three times a week.	\N	\N	\N	\N	\N	4	\N	fill	["studies"]
14	6	Cats ___ (not / like) water.	\N	\N	\N	\N	\N	5	\N	fill	["don't like","do not like"]
15	7	Water ___ at 100 degrees Celsius.	boil	boils	boiling	is boil	B	1	\N	mcq	\N
16	7	The sun ___ in the east.	rise	rises	rising	rose	B	2	\N	mcq	\N
17	7	Many people believe that exercise ___ mental health.	improve	improves	improving	are improve	B	3	\N	mcq	\N
18	7	Plants ___ sunlight to make their food.	needs	need	needing	is need	B	4	\N	mcq	\N
19	7	Bees ___ (make) honey from flowers.	\N	\N	\N	\N	\N	5	\N	fill	["make"]
20	8	Most employees ___ to work by bus.	commutes	commute	commuting	is commute	B	1	\N	mcq	\N
21	8	The report ___ the sales figures for each quarter.	show	shows	showing	are show	B	2	\N	mcq	\N
22	8	My sister ___ like spicy food.	don't	doesn't	isn't	not	B	3	\N	mcq	\N
23	8	Cats ___ (not / like) water.	\N	\N	\N	\N	\N	4	\N	fill	["don't like","do not like"]
24	8	The shop ___ (not / open) on Sundays.	\N	\N	\N	\N	\N	5	\N	fill	["doesn't open","does not open"]
25	9	Water ___ at 100 degrees Celsius.	boil	boils	boiling	is boil	B	1	\N	mcq	\N
26	9	It ___ a lot in this region during the rainy season.	rain	rains	raining	is rain	B	2	\N	mcq	\N
27	9	Plants ___ sunlight to make their food.	needs	need	needing	is need	B	3	\N	mcq	\N
28	9	The train ___ (leave) at 7:30 every morning.	\N	\N	\N	\N	\N	4	\N	fill	["leaves"]
29	9	Bees ___ (make) honey from flowers.	\N	\N	\N	\N	\N	5	\N	fill	["make"]
30	10	Linh lives with her family.	\N	\N	\N	\N	FALSE	1	4	tfng	\N
31	10	Linh goes jogging every morning.	\N	\N	\N	\N	TRUE	2	4	tfng	\N
32	10	Linh's apartment has three bedrooms.	\N	\N	\N	\N	NOT_GIVEN	3	4	tfng	\N
33	10	Linh works at a bookstore two days a week.	\N	\N	\N	\N	TRUE	4	4	tfng	\N
34	10	What does Linh often do at weekends?	She studies at the library.	She visits her grandparents.	She works at the bookstore.	She goes to the cinema.	B	5	4	mcq	\N
35	11	They ___ students at this university.	is	am	are	be	C	1	\N	mcq	\N
36	11	We ___ happy with the result.	is	am	are	be	C	2	\N	mcq	\N
37	11	She ___ to school every day.	go	goes	going	gone	B	3	\N	mcq	\N
38	11	I ___ (be) a student at EngPro.	\N	\N	\N	\N	\N	4	\N	fill	["am"]
39	11	My parents ___ (live) in Da Nang.	\N	\N	\N	\N	\N	5	\N	fill	["live"]
40	12	The meeting ___ at 9 a.m. every Monday.	start	starts	starting	is start	B	1	\N	mcq	\N
41	12	Our company ___ office supplies to local schools.	provide	provides	providing	are provide	B	2	\N	mcq	\N
42	12	The report ___ the sales figures for each quarter.	show	shows	showing	are show	B	3	\N	mcq	\N
43	12	The manager ___ (check) the reports every Friday.	\N	\N	\N	\N	\N	4	\N	fill	["checks"]
44	12	The train ___ (leave) at 7:30 every morning.	\N	\N	\N	\N	\N	5	\N	fill	["leaves"]
45	13	___ he work in a bank?	Do	Does	Is	Are	B	1	\N	mcq	\N
46	13	How often ___ you check your email?	do	does	are	is	A	2	\N	mcq	\N
47	13	I ___ coffee in the morning.	doesn't drink	don't drink	not drink	am not drink	B	3	\N	mcq	\N
48	13	___ (do) your teacher give homework every day?	\N	\N	\N	\N	\N	4	\N	fill	["does"]
49	13	The shop ___ (not / open) on Sundays.	\N	\N	\N	\N	\N	5	\N	fill	["doesn't open","does not open"]
50	14	Our company ___ office supplies to local schools.	provide	provides	providing	are provide	B	1	\N	mcq	\N
51	14	Most employees ___ to work by bus.	commutes	commute	commuting	is commute	B	2	\N	mcq	\N
52	14	The report ___ the sales figures for each quarter.	show	shows	showing	are show	B	3	\N	mcq	\N
53	14	The manager ___ (check) the reports every Friday.	\N	\N	\N	\N	\N	4	\N	fill	["checks"]
54	14	She ___ (study) English three times a week.	\N	\N	\N	\N	\N	5	\N	fill	["studies"]
55	15	The cafeteria serves hot meals all day.	\N	\N	\N	\N	FALSE	1	5	tfng	\N
56	15	Employees can order dinner online.	\N	\N	\N	\N	TRUE	2	5	tfng	\N
57	15	The cafeteria is open on Saturdays.	\N	\N	\N	\N	FALSE	3	5	tfng	\N
58	15	The cafeteria changes its prices every month.	\N	\N	\N	\N	NOT_GIVEN	4	5	tfng	\N
59	15	What time does the cafeteria close on weekdays?	7:00 a.m.	11:30 a.m.	3:00 p.m.	4:00 p.m.	C	5	5	mcq	\N
60	16	The meeting ___ at 9 a.m. every Monday.	start	starts	starting	is start	B	1	\N	mcq	\N
61	16	The library ___ at 8 p.m. on weekdays.	close	closes	closing	are close	B	2	\N	mcq	\N
62	16	How often ___ you check your email?	do	does	are	is	A	3	\N	mcq	\N
63	16	The train ___ (leave) at 7:30 every morning.	\N	\N	\N	\N	\N	4	\N	fill	["leaves"]
64	16	___ (do) your teacher give homework every day?	\N	\N	\N	\N	\N	5	\N	fill	["does"]
65	17	Water ___ at 100 degrees Celsius.	boil	boils	boiling	is boil	B	1	\N	mcq	\N
66	17	The sun ___ in the east.	rise	rises	rising	rose	B	2	\N	mcq	\N
67	17	Plants ___ sunlight to make their food.	needs	need	needing	is need	B	3	\N	mcq	\N
68	17	Bees ___ (make) honey from flowers.	\N	\N	\N	\N	\N	4	\N	fill	["make"]
69	17	He ___ (watch) TV every evening.	\N	\N	\N	\N	\N	5	\N	fill	["watches"]
70	18	Many people believe that exercise ___ mental health.	improve	improves	improving	are improve	B	1	\N	mcq	\N
71	18	Most employees ___ to work by bus.	commutes	commute	commuting	is commute	B	2	\N	mcq	\N
72	18	My brother ___ football on Sundays.	play	plays	playing	is play	B	3	\N	mcq	\N
73	18	My parents ___ (live) in Da Nang.	\N	\N	\N	\N	\N	4	\N	fill	["live"]
74	18	Cats ___ (not / like) water.	\N	\N	\N	\N	\N	5	\N	fill	["don't like","do not like"]
75	19	The sun causes water to evaporate.	\N	\N	\N	\N	TRUE	1	6	tfng	\N
76	19	Clouds form when water vapor becomes warmer.	\N	\N	\N	\N	FALSE	2	6	tfng	\N
77	19	Transpiration happens through the roots of plants.	\N	\N	\N	\N	FALSE	3	6	tfng	\N
78	19	Snow falls more often than rain.	\N	\N	\N	\N	NOT_GIVEN	4	6	tfng	\N
79	19	What is transpiration?	Water falling as rain	Water vapor released by plants	Water moving into oceans	Clouds forming in the sky	B	5	6	mcq	\N
\.


--
-- Data for Name: teacher_feedback; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.teacher_feedback (id, teacher_id, student_id, course_id, lecture_id, content, created_at, updated_at) FROM stdin;
1	2	3	1	1	cfdgdfgfdgdfgdfgdfg	2026-09-17 03:06:04.208019+00	2026-09-17 03:06:04.208019+00
\.


--
-- Data for Name: test_answers; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.test_answers (id, result_id, question_id, chosen, is_correct) FROM stdin;
1	2	2	B	1
2	2	3	C	1
3	3	3	B	0
4	3	2	A	0
\.


--
-- Data for Name: test_attempts; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.test_attempts (id, user_id, test_id, admin_test_id, started_at, deadline_at, question_order, option_orders, answers, audio_plays, saved_at, submitted_at, result_id, time_expired) FROM stdin;
1	3	3	\N	2026-09-18 07:56:12.980791+00	2026-09-18 08:26:12.980791+00	[2,3]	{"2":["A","B","D","C"],"3":["B","C","A","D"]}	{"2":"B","3":"B"}	{}	2026-09-18 07:56:21.02679+00	2026-09-18 07:56:22.090398+00	2	0
2	3	3	\N	2026-09-18 07:56:38.79312+00	2026-09-18 08:26:38.79312+00	[3,2]	{"2":["B","C","D","A"],"3":["B","C","D","A"]}	{"2":"D","3":"A"}	{}	2026-09-18 07:56:45.449065+00	2026-09-18 07:56:46.017191+00	3	0
\.


--
-- Data for Name: test_results; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.test_results (id, user_id, test_id, score, passed, submitted_at, correct, total, due_at, is_late) FROM stdin;
1	3	1	100.00	1	2026-09-16 16:02:40.320517+00	\N	\N	\N	0
2	3	3	100.00	1	2026-09-18 07:56:22.106483+00	2	2	\N	0
3	3	3	0.00	0	2026-09-18 07:56:46.031096+00	0	2	\N	0
\.


--
-- Data for Name: test_sections; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.test_sections (id, test_id, admin_test_id, type, title, instructions, audio_path, audio_size, audio_duration, max_plays, transcript, passage, order_num, created_at) FROM stdin;
4	10	\N	reading	Reading: A student's daily life	Read the passage and answer the questions. Choose TRUE, FALSE or NOT GIVEN.	\N	\N	\N	0	\N	Linh is a second-year student at a university in Hanoi. She lives in a small apartment near the campus with two friends. Every morning, she gets up at six o'clock and goes jogging in the park. She usually has breakfast at a café on her way to class.\n\nLinh studies economics, and she has classes from Monday to Friday. On Tuesdays and Thursdays, she works part-time at a bookstore. She doesn't go out much during the week because she needs time to study. At weekends, she often visits her grandparents in the countryside.	1	2026-09-22 14:53:50.836163+00
5	15	\N	reading	Part 7: Staff notice	Read the notice and answer the questions.	\N	\N	\N	0	\N	NOTICE TO ALL STAFF\n\nThe office cafeteria opens at 7:00 a.m. and closes at 3:00 p.m. from Monday to Friday. Hot meals are available from 11:30 a.m. to 1:30 p.m. Employees who work late can order dinner through the online system before 4:00 p.m.\n\nThe cafeteria does not open on weekends or public holidays. For questions, please contact the Facilities Department at extension 204.	1	2026-09-22 14:53:50.836163+00
6	19	\N	reading	Reading: The water cycle	Read the passage and answer the questions. Choose TRUE, FALSE or NOT GIVEN.	\N	\N	\N	0	\N	Water constantly moves between the Earth's surface and the atmosphere. The sun heats water in oceans, lakes, and rivers, and the water evaporates into the air. As water vapor rises, it cools and condenses into tiny droplets that form clouds.\n\nWhen these droplets become heavy, they fall back to the ground as rain or snow. Plants also release water vapor through their leaves, a process that scientists call transpiration. Together, these processes keep the amount of water on Earth almost the same over time.	1	2026-09-22 14:53:50.836163+00
7	\N	1	reading	Reading: A student's daily life	Read the passage and answer the questions. Choose TRUE, FALSE or NOT GIVEN.	\N	\N	\N	0	\N	Linh is a second-year student at a university in Hanoi. She lives in a small apartment near the campus with two friends. Every morning, she gets up at six o'clock and goes jogging in the park. She usually has breakfast at a café on her way to class.\n\nLinh studies economics, and she has classes from Monday to Friday. On Tuesdays and Thursdays, she works part-time at a bookstore. She doesn't go out much during the week because she needs time to study. At weekends, she often visits her grandparents in the countryside.	1	2026-09-22 14:53:50.836163+00
8	\N	2	reading	Part 7: Staff notice	Read the notice and answer the questions.	\N	\N	\N	0	\N	NOTICE TO ALL STAFF\n\nThe office cafeteria opens at 7:00 a.m. and closes at 3:00 p.m. from Monday to Friday. Hot meals are available from 11:30 a.m. to 1:30 p.m. Employees who work late can order dinner through the online system before 4:00 p.m.\n\nThe cafeteria does not open on weekends or public holidays. For questions, please contact the Facilities Department at extension 204.	1	2026-09-22 14:53:50.836163+00
9	\N	3	reading	Reading: The water cycle	Read the passage and answer the questions. Choose TRUE, FALSE or NOT GIVEN.	\N	\N	\N	0	\N	Water constantly moves between the Earth's surface and the atmosphere. The sun heats water in oceans, lakes, and rivers, and the water evaporates into the air. As water vapor rises, it cools and condenses into tiny droplets that form clouds.\n\nWhen these droplets become heavy, they fall back to the ground as rain or snow. Plants also release water vapor through their leaves, a process that scientists call transpiration. Together, these processes keep the amount of water on Earth almost the same over time.	1	2026-09-22 14:53:50.836163+00
10	\N	6	reading	Reading: The water cycle	Read the passage and answer the questions. Choose TRUE, FALSE or NOT GIVEN.	\N	\N	\N	0	\N	Water constantly moves between the Earth's surface and the atmosphere. The sun heats water in oceans, lakes, and rivers, and the water evaporates into the air. As water vapor rises, it cools and condenses into tiny droplets that form clouds.\n\nWhen these droplets become heavy, they fall back to the ground as rain or snow. Plants also release water vapor through their leaves, a process that scientists call transpiration. Together, these processes keep the amount of water on Earth almost the same over time.	1	2026-09-22 14:53:50.836163+00
\.


--
-- Data for Name: tests; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.tests (id, course_id, lecture_id, title, duration_minutes, num_questions, pass_percent, created_at, max_attempts, shuffle_questions, shuffle_options) FROM stdin;
1	1	1	gfcgffg	30	0	60	2026-09-16 16:02:02.486471+00	0	0	0
3	1	2	test 1	30	2	100	2026-09-18 07:52:20.827275+00	0	1	1
4	2	3	test 1	30	1	60	2026-09-19 14:47:27.404153+00	0	1	1
5	3	4	Kiểm tra bài 1: Thì hiện tại đơn: định nghĩa và công thức	15	5	60	2026-07-31 12:11:00+00	0	0	0
6	3	5	Kiểm tra bài 2: Hiện tại đơn trong IELTS Speaking Part 1: nói về thói quen	15	5	60	2026-07-31 12:11:00+00	0	0	0
7	3	6	Kiểm tra bài 3: Viết về sự thật hiển nhiên trong Writing Task 2	15	5	60	2026-07-31 12:11:00+00	0	0	0
8	4	7	Kiểm tra bài 1: Ôn nhanh hiện tại đơn và lỗi chia động từ thường gặp	15	5	60	2026-08-08 12:15:00+00	0	0	0
9	4	8	Kiểm tra bài 2: Mô tả quy trình bằng hiện tại đơn trong Writing Task 1	15	5	60	2026-08-08 12:15:00+00	0	0	0
10	4	9	Kiểm tra bài 3: Reading: nhận diện thói quen và sự thật trong bài đọc	15	5	60	2026-08-08 12:15:00+00	0	0	0
11	5	10	Kiểm tra bài 1: Hiện tại đơn: động từ to be và động từ thường	15	5	60	2026-07-26 12:46:00+00	0	0	0
12	5	11	Kiểm tra bài 2: TOEIC Part 5: chọn dạng đúng của động từ	15	5	60	2026-07-26 12:46:00+00	0	0	0
13	5	12	Kiểm tra bài 3: TOEIC Part 2: câu hỏi Do / Does và cách trả lời	15	5	60	2026-07-26 12:46:00+00	0	0	0
14	6	13	Kiểm tra bài 1: Hòa hợp chủ ngữ và động từ ở thì hiện tại đơn	15	5	60	2026-08-15 12:26:00+00	0	0	0
15	6	14	Kiểm tra bài 2: TOEIC Part 7: đọc thông báo và lịch trình	15	5	60	2026-08-15 12:26:00+00	0	0	0
16	6	15	Kiểm tra bài 3: TOEIC Part 3: hội thoại về công việc hằng ngày	15	5	60	2026-08-15 12:26:00+00	0	0	0
17	7	16	Kiểm tra bài 1: Hiện tại đơn trong văn phong học thuật	15	5	60	2026-08-22 12:37:00+00	0	0	0
18	7	17	Kiểm tra bài 2: Academic Discussion: nêu quan điểm bằng hiện tại đơn	15	5	60	2026-08-22 12:37:00+00	0	0	0
19	7	18	Kiểm tra bài 3: TOEFL Reading: sự thật khoa học và thì hiện tại đơn	15	5	60	2026-08-22 12:37:00+00	0	0	0
\.


--
-- Data for Name: users; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.users (id, name, email, password, role, phone, specialty, avatar, cv_url, status, created_at, updated_at, sound_effects, totp_enabled, totp_secret, totp_pending_secret, totp_recovery_codes, deleted_at, email_verified_at, email_reminders, session_version, bio, ai_language, ui_language) FROM stdin;
3	Danh	danh@gmail.com	$2b$12$FVNGBemdBGn9BFY2TgNNleZHQlMG3zq9VFyB6NQ8uN6cDuiEmY9hS	user	\N	\N	uploads/avatars/u3_1789577173238_og1toy9c6ur.jpg	\N	active	2026-09-16 15:52:43.575489+00	2026-09-25 01:43:00.440471+00	0	0	\N	\N	\N	\N	\N	0	0	\N	vi	vi
1	Quản trị viên	admin@gmail.com	$2b$12$FVNGBemdBGn9BFY2TgNNleZHQlMG3zq9VFyB6NQ8uN6cDuiEmY9hS	admin	\N	\N	\N	\N	active	2026-09-16 15:52:43.575489+00	2026-09-22 15:42:44.704499+00	1	0	\N	\N	\N	\N	\N	1	0	\N	en	vi
2	Hoàng	hoang@gmail.com	$2b$12$FVNGBemdBGn9BFY2TgNNleZHQlMG3zq9VFyB6NQ8uN6cDuiEmY9hS	gv	\N	IELTS	\N	\N	active	2026-09-16 15:52:43.575489+00	2026-09-22 15:42:44.704499+00	1	0	\N	\N	\N	\N	\N	1	0	\N	en	vi
11	Nguyễn thị Hà	trandanh130423@gmail.com	$2b$12$RdKpkyQeYmN1jzfSYTzMmuW/kjKdEOVLFVKRbzM7ktnHfYgD9LsYe	gv	\N	\N	\N	uploads/cv/cv_1790090708859_9e8jq4ymi9t.docx	active	2026-09-22 15:25:09.249036+00	2026-09-22 15:42:44.704499+00	1	0	\N	\N	\N	\N	\N	1	0	\N	en	vi
10	Trần Đình Thuận	trandinhthuan111955@gmail.com	$2b$10$dnoaUCilgbRboj7UQo0cl.bhOOhVOw61/mywqatGbwWj0pQs1LJEG	user	\N	\N	\N	\N	active	2026-09-22 15:23:08.546421+00	2026-09-22 15:42:44.704499+00	1	0	\N	\N	\N	\N	\N	1	1	\N	en	vi
\.


--
-- Data for Name: writing_prompts; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.writing_prompts (id, task_type, title, prompt_text, min_words, time_minutes, status, created_by, created_at) FROM stdin;
1	ielts_task2	Working from home	Some people believe that working from home is more productive than working in an office. To what extent do you agree or disagree? Give reasons for your answer and include any relevant examples from your own knowledge or experience.	250	40	active	1	2026-09-17 18:01:17.75325+00
2	ielts_task2	Technology and daily life	Some people think that modern technology has made our lives more complicated, while others believe it has made life easier. Discuss both views and give your own opinion.	250	40	active	1	2026-09-17 18:01:17.75325+00
3	ielts_task1	Household spending chart	The chart below shows the percentage of household income spent on food, housing, transport and entertainment by families in one country in 2000 and 2020. Spending on food fell from 35% to 20%, housing rose from 25% to 38%, transport stayed at about 15%, and entertainment rose from 10% to 17%. Summarise the information by selecting and reporting the main features, and make comparisons where relevant.	150	20	active	1	2026-09-17 18:01:17.75325+00
4	toeic_opinion	Studying abroad	Do you agree or disagree with the following statement? Students learn more when they study abroad than when they study in their own country. Use specific reasons and examples to support your opinion.	300	30	active	1	2026-09-17 18:01:17.75325+00
6	ielts_task2	1	In some countries, celebrities complain about the way the media publicize their private lives. Some people say that they should accept it as part of their fame. To what extent do you agree or disagree?	250	40	personal	3	2026-09-18 08:18:34.795165+00
\.


--
-- Data for Name: writing_submissions; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.writing_submissions (id, user_id, prompt_id, essay, word_count, status, overall_score, scale_max, result, error, model, created_at, graded_at, integrity) FROM stdin;
1	3	1	fdhgfhfghfghgfhfgbfghbgfdssađávdsv sfdsfmndsjkfndsfjkndsjfnsdfjkdsnf kjsdf dskjf dsjfk sdfksdf sdjkf sdkjds ksdjf sdk sdfkdsf sdf fjkdbfsdfb s fk fkew bfwke fwẹk fewkf ừe ewk ewfk èke fw èkjewkfek fewkjf ewkjf. ừe ewew fjkew few ewkf ư	33	graded	1.0	9.0	{"criteria":[{"name":"Task Response","score":1,"comment":"Bài viết chứa toàn các ký tự vô nghĩa, không phải là tiếng Anh và hoàn toàn không trả lời yêu cầu của đề bài. Bài viết cũng vi phạm nghiêm trọng về độ dài tối thiểu khi chỉ có 33 từ so với yêu cầu 250 từ."},{"name":"Coherence and Cohesion","score":1,"comment":"Bài viết không chứa các câu văn hay ý tưởng có nghĩa để nối kết. Không có cấu trúc đoạn văn hay phương tiện liên kết nào được sử dụng."},{"name":"Lexical Resource","score":1,"comment":"Bài viết không sử dụng từ vựng tiếng Anh chuẩn xác mà chỉ gồm chuỗi ký tự ngẫu nhiên. Do đó không thể đánh giá được vốn từ vựng của bạn."},{"name":"Grammatical Range and Accuracy","score":1,"comment":"Không có câu văn hay cấu trúc ngữ pháp nào xuất hiện trong bài. Các ký tự hoàn toàn vô nghĩa và không tuân theo quy tắc ngữ pháp tiếng Anh."}],"overall_comment":"Bài viết của bạn chưa đạt yêu cầu vì chỉ chứa các ký tự gõ phím vô nghĩa, không phải là tiếng Anh và thiếu số từ tối thiểu rất nhiều (33/250 từ). Để đạt kết quả tốt trong kỳ thi IELTS, bạn cần viết một bài văn hoàn chỉnh bằng tiếng Anh, phân tích trực tiếp vấn đề được đưa ra trong đề bài.","strengths":["Hiện tại chưa có điểm mạnh nào do bài viết không phải là văn bản tiếng Anh có nghĩa."],"improvements":["Viết một bài hoàn chỉnh bằng tiếng Anh có nghĩa, tập trung trả lời câu hỏi của đề bài.","Đảm bảo đạt số từ tối thiểu là 250 từ cho bài thi IELTS Writing Task 2.","Lập dàn ý rõ ràng gồm Mở bài, các đoạn Thân bài và Kết bài trước khi viết."],"corrections":[{"original":"fdhgfhfghfghgfhfgbfghbgfdssađávdsv sfdsfmndsjkfndsfjkndsjfnsdfjkdsnf kjsdf dskjf dsjfk sdfksdf sdjkf sdkjds ksdjf sdk sdfkdsf sdf fjkdbfsdfb s fk fkew bfwke fwẹk fewkf ừe ewk ewfk èke fw èkjewkfek fewkjf ewkjf.","corrected":"I completely agree with the idea that working from home enhances employee productivity compared to traditional office environments.","explanation":"Đoạn văn gốc chỉ chứa chuỗi ký tự gõ ngẫu nhiên. Bạn cần thay thế bằng câu tiếng Anh có nghĩa để nêu rõ quan điểm cá nhân về đề bài."}],"sample_paragraph":"Working from home offers several clear advantages in terms of employee productivity. Firstly, remote workers eliminate the need for daily commutes, which saves valuable time and reduces fatigue, allowing them to focus more energy on their primary tasks. Furthermore, a personalized home environment often presents fewer immediate office distractions, enabling individuals to concentrate better on complex projects."}	\N	gemini-3.6-flash	2026-09-17 18:05:13.64286+00	2026-09-17 18:05:28.213575+00	\N
2	3	1	Many people believe that technology has made our lives more complicated. In my opinion this is partly true, but the benefits are bigger. Firstly, online banking save a lot of time because we can pay bills at home. Secondly, my sister have more time for study since she use learning apps. However, some people spend too many hours on their phone and feel tired.	64	graded	3.0	9.0	{"criteria":[{"name":"Task Response","score":2,"comment":"Bài viết hoàn toàn lạc đề so với yêu cầu của đề bài (bàn luận về năng suất làm việc tại nhà so với ở văn phòng), vì bạn lại tập trung viết về tác động chung của công nghệ với các ví dụ như \\"online banking\\" và \\"learning apps\\". Đồng thời, dung lượng bài viết chỉ vỏn vẹn 64 từ, thiếu hụt nghiêm trọng so với tiêu chuẩn tối thiểu 250 từ của IELTS Writing Task 2."},{"name":"Coherence and Cohesion","score":3,"comment":"Bài viết chưa tạo thành một bài văn hoàn chỉnh mà chỉ là một đoạn ngắn với các từ nối cơ bản như \\"Firstly\\", \\"Secondly\\", \\"However\\". Do nội dung lạc đề và quá ngắn, các ý chưa được liên kết hay phát triển thành cấu trúc đoạn văn tiêu chuẩn."},{"name":"Lexical Resource","score":3,"comment":"Vốn từ vựng rất hạn chế và dừng ở mức sơ cấp như \\"pay bills\\", \\"learning apps\\", \\"feel tired\\". Bạn chưa thể hiện được từ vựng liên quan đến chủ đề công việc, môi trường làm việc hay năng suất lao động."},{"name":"Grammatical Range and Accuracy","score":3,"comment":"Cấu trúc câu rất đơn giản và mắc nhiều lỗi hòa hợp chủ ngữ - động từ cơ bản như \\"online banking save\\", \\"my sister have\\" hay \\"she use\\". Phạm vi ngữ pháp chưa đạt yêu cầu cho một bài viết Task 2."}],"overall_comment":"Bài viết của bạn nhận mức điểm rất thấp do hai lý do chính: bài viết hoàn toàn lạc đề và độ dài quá ngắn (chỉ 64 từ so với 250 từ tối thiểu). Bạn đã nhầm lẫn chủ đề làm việc tại nhà (working from home) sang chủ đề ảnh hưởng của công nghệ nói chung. Để cải thiện, bạn cần luyện tập phân tích đề kĩ càng, lập dàn ý trước khi viết và đảm bảo viết đủ độ dài quy định.","strengths":["Có ý thức sử dụng các từ nối cơ bản (Firstly, Secondly, However) để phân tách các câu."],"improvements":["Đọc kỹ đề bài để xác định đúng từ khóa chính (working from home, office, productive) trước khi làm bài.","Đảm bảo bài viết đạt độ dài tối thiểu 250 từ với cấu trúc 4 đoạn rõ ràng (Mở bài, 2 đoạn Thân bài, Kết bài).","Ôn tập lại quy tắc hòa hợp giữa chủ ngữ và động từ ở thì hiện tại đơn."],"corrections":[{"original":"In my opinion this","corrected":"In my opinion, this","explanation":"Cần sử dụng dấu phẩy sau cụm trạng ngữ mở đầu 'In my opinion'."},{"original":"online banking save","corrected":"online banking saves","explanation":"'Online banking' là chủ ngữ số ít / không đếm được, động từ 'save' cần chia ở thì hiện tại đơn là 'saves'."},{"original":"my sister have","corrected":"my sister has","explanation":"'My sister' là chủ ngữ số ít ngôi thứ ba, động từ 'have' phải chia thành 'has'."},{"original":"since she use","corrected":"since she uses","explanation":"Chủ ngữ 'she' đi với động từ ở thì hiện tại đơn cần thêm 's' thành 'uses'."}],"sample_paragraph":"On the one hand, working from home can significantly improve employees' productivity. Firstly, working remotely eliminates the daily commute, which saves a lot of time and energy for staff members. Secondly, without office distractions such as noise or unexpected meetings, employees can focus better on their tasks. For instance, many people find that working in a quiet home environment allows them to complete work much faster than in a crowded office."}	\N	gemini-3.6-flash	2026-09-18 07:37:16.276195+00	2026-09-18 07:37:32.679498+00	\N
3	3	6	The media's extensive coverage of celebrities' private lives has long been a subject of public debate. While some people argue that famous individuals should accept such attention as an inevitable consequence of their popularity, I disagree with this view because public interest should have reasonable limits and celebrities remain entitled to privacy.\n\nThose who believe that public figures should tolerate media scrutiny may have several arguments. They may well argue that celebrities influence public attitudes and purchasing decisions, thereby creating legitimate public curiosity about their lives. For example, when actors or musicians promote products or advocate social causes, many people expect them to demonstrate consistency between their public image and personal conduct. Nevertheless, this argument does not justify unrestricted intrusion into their private affairs. This is because details regarding family relationships, romantic lives, or personal struggles are often unrelated to their professional responsibilities and therefore should remain beyond the reach of sensational media coverage.\n\nIn my opinion, celebrities should not be expected to sacrifice their privacy simply because they are well known. Chief among the reasons is that the right to privacy is a fundamental human right that should not disappear as a result of fame. Constant surveillance by photographers and reporters can place considerable psychological pressure on public figures, thereby diminishing their overall well-being. Another point worth mentioning is that the media should prioritize responsible journalism over commercial gain. Rather than exploiting private scandals to attract audiences, news organizations should focus on celebrities' professional achievements and contributions to society. Doing so can still satisfy the public's interest while fostering a healthier media environment based on respect and ethical reporting.\n\nIn conclusion, although celebrities should expect a certain level of public attention because of their influence, I firmly disagree that they must accept excessive media intrusion into their private lives. Respecting personal privacy while encouraging responsible journalism is a far more balanced approach.	313	graded	8.5	9.0	{"criteria":[{"name":"Task Response","score":8.5,"comment":"Bài viết trả lời trọn vẹn và đầy đủ các yêu cầu của đề bài, thể hiện rõ lập luận phủ định việc người nổi tiếng bắt buộc phải chấp nhận sự can thiệp đời tư. Bạn thừa nhận góc nhìn đối lập trước khi đưa ra các phản bác chặt chẽ (ví dụ: chi tiết về gia đình hay tình cảm không liên quan đến trách nhiệm nghề nghiệp), giúp quan điểm cá nhân đạt độ thuyết phục cao."},{"name":"Coherence and Cohesion","score":8.5,"comment":"Bố cục bài viết được tổ chức vô cùng mạch lạc và chuẩn mực. Việc chuyển ý giữa các câu và các đoạn diễn ra tự nhiên thông qua các từ nối nâng cao như \\"Nevertheless\\", \\"Chief among the reasons is that\\", và \\"Rather than\\"."},{"name":"Lexical Resource","score":8.5,"comment":"Vốn từ vựng rất phong phú, chính xác và chuẩn phong văn akademisk. Các từ/cụm từ như \\"sensational media coverage\\", \\"fundamental human right\\", \\"constant surveillance\\" hay \\"ethical reporting\\" được sử dụng tự nhiên và đúng ngữ cảnh."},{"name":"Grammatical Range and Accuracy","score":8.5,"comment":"Khả năng kiểm soát ngữ pháp cực kỳ tốt, kết hợp linh hoạt các cấu trúc câu phức và các phó từ liên kết mệnh đề (ví dụ: \\"thereby creating...\\", \\"thereby diminishing...\\"). Toàn bài gần như không xuất hiện lỗi ngữ pháp."}],"overall_comment":"Bài viết của bạn đạt chất lượng rất cao, hoàn toàn tiệm cận mức Band 8.5 trong kỳ thi IELTS Writing Task 2. Tư duy lập luận mạch lạc, góc nhìn đa chiều cùng vốn từ vựng và ngữ pháp mượt mà giúp bài viết xuất sắc ở mọi tiêu chí. Bạn chỉ cần duy trì phong độ này và quản lý tốt thời gian trong phòng thi thực tế.","strengths":["Lập luận chặt chẽ, tư duy phân tích sắc bén khi kết hợp cân bằng giữa thừa nhận quan điểm đối lập và khẳng định lập trường.","Sử dụng từ vựng nâng cao tự nhiên, chính xác, khớp hoàn hảo với chủ đề media & privacy.","Cấu trúc câu phong phú, kiểm soát ngữ pháp gần như tuyệt đối."],"improvements":["Tinh chỉnh một vài cụm từ danh từ nhỏ để câu văn tự nhiên hơn nữa ở mức điểm tuyệt đối.","Đảm bảo duy trì tốc độ phân tích và viết bài này trong khoảng thời gian tối đa 40 phút của bài thi Task 2."],"corrections":[{"original":"details regarding family relationships, romantic lives, or personal struggles","corrected":"details regarding family relationships, romantic life, or personal struggles","explanation":"Dùng dạng số ít \\"romantic life\\" giúp chuỗi danh từ khi liệt kê các khía cạnh đời sống cá nhân trở nên tự nhiên hơn trong tiếng Anh."},{"original":"satisfy the public's interest","corrected":"satisfy public interest","explanation":"Cụm danh từ \\"public interest\\" (lợi ích/sự quan tâm của công chúng) thường được dùng không có mạo từ \\"the\\" và không cần sở hữu cách \\"'s\\" trong văn phong học thuật trang trọng."}],"sample_paragraph":"Proponents of unrestricted media coverage often contend that public figures must endure relentless scrutiny as an unwritten condition of their celebrity status. Given their profound influence on consumer behavior and social values, celebrities are frequently expected to align their personal lives with their public personas. Nevertheless, this premise fails to justify the unwarranted invasion of their private spheres. Personal matters, such as familial disputes, romantic entanglements, or health struggles, bear no direct relevance to their professional capabilities and should therefore remain firmly off-limits to predatory journalism."}	\N	gemini-3.6-flash	2026-09-18 08:18:48.633111+00	2026-09-18 08:19:08.158145+00	\N
\.


--
-- Name: admin_questions_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.admin_questions_id_seq', 53, true);


--
-- Name: admin_test_answers_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.admin_test_answers_id_seq', 35, true);


--
-- Name: admin_test_results_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.admin_test_results_id_seq', 4, true);


--
-- Name: admin_tests_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.admin_tests_id_seq', 6, true);


--
-- Name: ai_explanations_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.ai_explanations_id_seq', 1, true);


--
-- Name: ai_insights_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.ai_insights_id_seq', 3, true);


--
-- Name: ai_usage_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.ai_usage_id_seq', 40, true);


--
-- Name: categories_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.categories_id_seq', 3, true);


--
-- Name: contact_messages_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.contact_messages_id_seq', 1, true);


--
-- Name: contact_replies_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.contact_replies_id_seq', 3, true);


--
-- Name: course_reviews_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.course_reviews_id_seq', 3, true);


--
-- Name: courses_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.courses_id_seq', 7, true);


--
-- Name: email_codes_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.email_codes_id_seq', 2, true);


--
-- Name: email_reminders_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.email_reminders_id_seq', 1, false);


--
-- Name: enrollments_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.enrollments_id_seq', 11, true);


--
-- Name: feedback_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.feedback_id_seq', 1, false);


--
-- Name: lecture_answers_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.lecture_answers_id_seq', 2, true);


--
-- Name: lecture_progress_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.lecture_progress_id_seq', 21, true);


--
-- Name: lecture_questions_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.lecture_questions_id_seq', 3, true);


--
-- Name: lectures_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.lectures_id_seq', 18, true);


--
-- Name: materials_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.materials_id_seq', 19, true);


--
-- Name: notifications_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.notifications_id_seq', 2778, true);


--
-- Name: payments_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.payments_id_seq', 1, false);


--
-- Name: placement_results_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.placement_results_id_seq', 1, true);


--
-- Name: questions_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.questions_id_seq', 79, true);


--
-- Name: teacher_feedback_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.teacher_feedback_id_seq', 1, true);


--
-- Name: test_answers_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.test_answers_id_seq', 59, true);


--
-- Name: test_attempts_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.test_attempts_id_seq', 2, true);


--
-- Name: test_results_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.test_results_id_seq', 14, true);


--
-- Name: test_sections_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.test_sections_id_seq', 10, true);


--
-- Name: tests_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.tests_id_seq', 19, true);


--
-- Name: users_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.users_id_seq', 11, true);


--
-- Name: writing_prompts_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.writing_prompts_id_seq', 6, true);


--
-- Name: writing_submissions_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.writing_submissions_id_seq', 3, true);


--
-- Name: admin_questions admin_questions_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.admin_questions
    ADD CONSTRAINT admin_questions_pkey PRIMARY KEY (id);


--
-- Name: admin_test_answers admin_test_answers_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.admin_test_answers
    ADD CONSTRAINT admin_test_answers_pkey PRIMARY KEY (id);


--
-- Name: admin_test_results admin_test_results_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.admin_test_results
    ADD CONSTRAINT admin_test_results_pkey PRIMARY KEY (id);


--
-- Name: admin_tests admin_tests_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.admin_tests
    ADD CONSTRAINT admin_tests_pkey PRIMARY KEY (id);


--
-- Name: ai_explanations ai_explanations_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.ai_explanations
    ADD CONSTRAINT ai_explanations_pkey PRIMARY KEY (id);


--
-- Name: ai_insights ai_insights_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.ai_insights
    ADD CONSTRAINT ai_insights_pkey PRIMARY KEY (id);


--
-- Name: ai_usage ai_usage_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.ai_usage
    ADD CONSTRAINT ai_usage_pkey PRIMARY KEY (id);


--
-- Name: categories categories_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.categories
    ADD CONSTRAINT categories_pkey PRIMARY KEY (id);


--
-- Name: contact_messages contact_messages_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.contact_messages
    ADD CONSTRAINT contact_messages_pkey PRIMARY KEY (id);


--
-- Name: contact_replies contact_replies_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.contact_replies
    ADD CONSTRAINT contact_replies_pkey PRIMARY KEY (id);


--
-- Name: course_reviews course_reviews_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.course_reviews
    ADD CONSTRAINT course_reviews_pkey PRIMARY KEY (id);


--
-- Name: courses courses_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.courses
    ADD CONSTRAINT courses_pkey PRIMARY KEY (id);


--
-- Name: email_codes email_codes_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.email_codes
    ADD CONSTRAINT email_codes_pkey PRIMARY KEY (id);


--
-- Name: email_reminders email_reminders_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.email_reminders
    ADD CONSTRAINT email_reminders_pkey PRIMARY KEY (id);


--
-- Name: enrollments enrollments_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.enrollments
    ADD CONSTRAINT enrollments_pkey PRIMARY KEY (id);


--
-- Name: feedback feedback_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.feedback
    ADD CONSTRAINT feedback_pkey PRIMARY KEY (id);


--
-- Name: learning_days learning_days_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.learning_days
    ADD CONSTRAINT learning_days_pkey PRIMARY KEY (user_id, day);


--
-- Name: lecture_answers lecture_answers_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.lecture_answers
    ADD CONSTRAINT lecture_answers_pkey PRIMARY KEY (id);


--
-- Name: lecture_progress lecture_progress_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.lecture_progress
    ADD CONSTRAINT lecture_progress_pkey PRIMARY KEY (id);


--
-- Name: lecture_questions lecture_questions_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.lecture_questions
    ADD CONSTRAINT lecture_questions_pkey PRIMARY KEY (id);


--
-- Name: lectures lectures_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.lectures
    ADD CONSTRAINT lectures_pkey PRIMARY KEY (id);


--
-- Name: materials materials_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.materials
    ADD CONSTRAINT materials_pkey PRIMARY KEY (id);


--
-- Name: notifications notifications_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.notifications
    ADD CONSTRAINT notifications_pkey PRIMARY KEY (id);


--
-- Name: payments payments_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.payments
    ADD CONSTRAINT payments_pkey PRIMARY KEY (id);


--
-- Name: payments payments_txn_ref_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.payments
    ADD CONSTRAINT payments_txn_ref_key UNIQUE (txn_ref);


--
-- Name: placement_results placement_results_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.placement_results
    ADD CONSTRAINT placement_results_pkey PRIMARY KEY (id);


--
-- Name: questions questions_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.questions
    ADD CONSTRAINT questions_pkey PRIMARY KEY (id);


--
-- Name: teacher_feedback teacher_feedback_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.teacher_feedback
    ADD CONSTRAINT teacher_feedback_pkey PRIMARY KEY (id);


--
-- Name: test_answers test_answers_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.test_answers
    ADD CONSTRAINT test_answers_pkey PRIMARY KEY (id);


--
-- Name: test_attempts test_attempts_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.test_attempts
    ADD CONSTRAINT test_attempts_pkey PRIMARY KEY (id);


--
-- Name: test_results test_results_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.test_results
    ADD CONSTRAINT test_results_pkey PRIMARY KEY (id);


--
-- Name: test_sections test_sections_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.test_sections
    ADD CONSTRAINT test_sections_pkey PRIMARY KEY (id);


--
-- Name: tests tests_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tests
    ADD CONSTRAINT tests_pkey PRIMARY KEY (id);


--
-- Name: ai_explanations uk_ai_explanations; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.ai_explanations
    ADD CONSTRAINT uk_ai_explanations UNIQUE (kind, question_id, chosen_key, content_hash);


--
-- Name: course_reviews uk_course_reviews; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.course_reviews
    ADD CONSTRAINT uk_course_reviews UNIQUE (course_id, user_id);


--
-- Name: email_reminders uk_email_reminders; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.email_reminders
    ADD CONSTRAINT uk_email_reminders UNIQUE (user_id, dedupe_key);


--
-- Name: enrollments uk_enrollment; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.enrollments
    ADD CONSTRAINT uk_enrollment UNIQUE (user_id, course_id);


--
-- Name: lecture_progress uk_lp; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.lecture_progress
    ADD CONSTRAINT uk_lp UNIQUE (user_id, lecture_id);


--
-- Name: notifications uk_notifications_dedupe; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.notifications
    ADD CONSTRAINT uk_notifications_dedupe UNIQUE (user_id, dedupe_key);


--
-- Name: teacher_feedback uk_tf; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.teacher_feedback
    ADD CONSTRAINT uk_tf UNIQUE (teacher_id, student_id, lecture_id);


--
-- Name: user_sessions user_sessions_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.user_sessions
    ADD CONSTRAINT user_sessions_pkey PRIMARY KEY (sid);


--
-- Name: users users_email_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_email_key UNIQUE (email);


--
-- Name: users users_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_pkey PRIMARY KEY (id);


--
-- Name: writing_prompts writing_prompts_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.writing_prompts
    ADD CONSTRAINT writing_prompts_pkey PRIMARY KEY (id);


--
-- Name: writing_submissions writing_submissions_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.writing_submissions
    ADD CONSTRAINT writing_submissions_pkey PRIMARY KEY (id);


--
-- Name: idx_admin_answers_question; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_admin_answers_question ON public.admin_test_answers USING btree (question_id);


--
-- Name: idx_admin_answers_result; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_admin_answers_result ON public.admin_test_answers USING btree (result_id);


--
-- Name: idx_admin_questions_section; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_admin_questions_section ON public.admin_questions USING btree (section_id);


--
-- Name: idx_admin_questions_test; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_admin_questions_test ON public.admin_questions USING btree (admin_test_id);


--
-- Name: idx_admin_results_user; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_admin_results_user ON public.admin_test_results USING btree (user_id);


--
-- Name: idx_admin_results_user_test; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_admin_results_user_test ON public.admin_test_results USING btree (user_id, admin_test_id);


--
-- Name: idx_ai_insights_user; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_ai_insights_user ON public.ai_insights USING btree (user_id, created_at DESC);


--
-- Name: idx_ai_usage_user; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_ai_usage_user ON public.ai_usage USING btree (user_id, feature, created_at DESC);


--
-- Name: idx_contact_messages_status; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_contact_messages_status ON public.contact_messages USING btree (status, created_at DESC);


--
-- Name: idx_contact_replies_message; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_contact_replies_message ON public.contact_replies USING btree (message_id, created_at);


--
-- Name: idx_course_reviews_course; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_course_reviews_course ON public.course_reviews USING btree (course_id, hidden, updated_at DESC);


--
-- Name: idx_courses_category; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_courses_category ON public.courses USING btree (category_id);


--
-- Name: idx_courses_status; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_courses_status ON public.courses USING btree (status);


--
-- Name: idx_courses_teacher; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_courses_teacher ON public.courses USING btree (teacher_id);


--
-- Name: idx_email_codes_user; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_email_codes_user ON public.email_codes USING btree (user_id, purpose, created_at DESC);


--
-- Name: idx_enrollments_course; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_enrollments_course ON public.enrollments USING btree (course_id);


--
-- Name: idx_lecture_answers_question; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_lecture_answers_question ON public.lecture_answers USING btree (question_id, created_at);


--
-- Name: idx_lecture_progress_lecture; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_lecture_progress_lecture ON public.lecture_progress USING btree (lecture_id);


--
-- Name: idx_lecture_questions_course; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_lecture_questions_course ON public.lecture_questions USING btree (course_id, status);


--
-- Name: idx_lecture_questions_lecture; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_lecture_questions_lecture ON public.lecture_questions USING btree (lecture_id, updated_at DESC);


--
-- Name: idx_lectures_course; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_lectures_course ON public.lectures USING btree (course_id);


--
-- Name: idx_materials_course; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_materials_course ON public.materials USING btree (course_id);


--
-- Name: idx_materials_lecture; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_materials_lecture ON public.materials USING btree (lecture_id);


--
-- Name: idx_notifications_user; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_notifications_user ON public.notifications USING btree (user_id, created_at DESC);


--
-- Name: idx_payments_enrollment; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_payments_enrollment ON public.payments USING btree (enrollment_id);


--
-- Name: idx_payments_user; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_payments_user ON public.payments USING btree (user_id, created_at DESC);


--
-- Name: idx_placement_results_user; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_placement_results_user ON public.placement_results USING btree (user_id, created_at DESC);


--
-- Name: idx_questions_section; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_questions_section ON public.questions USING btree (section_id);


--
-- Name: idx_questions_test; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_questions_test ON public.questions USING btree (test_id);


--
-- Name: idx_sections_admin_test; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_sections_admin_test ON public.test_sections USING btree (admin_test_id);


--
-- Name: idx_sections_test; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_sections_test ON public.test_sections USING btree (test_id);


--
-- Name: idx_teacher_feedback_course; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_teacher_feedback_course ON public.teacher_feedback USING btree (course_id, student_id);


--
-- Name: idx_test_answers_question; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_test_answers_question ON public.test_answers USING btree (question_id);


--
-- Name: idx_test_answers_result; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_test_answers_result ON public.test_answers USING btree (result_id);


--
-- Name: idx_test_attempts_deadline; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_test_attempts_deadline ON public.test_attempts USING btree (deadline_at) WHERE (submitted_at IS NULL);


--
-- Name: idx_test_results_test; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_test_results_test ON public.test_results USING btree (test_id);


--
-- Name: idx_test_results_user_test; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_test_results_user_test ON public.test_results USING btree (user_id, test_id);


--
-- Name: idx_tests_course; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_tests_course ON public.tests USING btree (course_id);


--
-- Name: idx_tests_lecture; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_tests_lecture ON public.tests USING btree (lecture_id);


--
-- Name: idx_user_sessions_expire; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_user_sessions_expire ON public.user_sessions USING btree (expire);


--
-- Name: idx_writing_submissions_user; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_writing_submissions_user ON public.writing_submissions USING btree (user_id, created_at DESC);


--
-- Name: uk_test_attempts_open_admin; Type: INDEX; Schema: public; Owner: -
--

CREATE UNIQUE INDEX uk_test_attempts_open_admin ON public.test_attempts USING btree (user_id, admin_test_id) WHERE ((submitted_at IS NULL) AND (admin_test_id IS NOT NULL));


--
-- Name: uk_test_attempts_open_course; Type: INDEX; Schema: public; Owner: -
--

CREATE UNIQUE INDEX uk_test_attempts_open_course ON public.test_attempts USING btree (user_id, test_id) WHERE ((submitted_at IS NULL) AND (test_id IS NOT NULL));


--
-- Name: courses trg_courses_updated_at; Type: TRIGGER; Schema: public; Owner: -
--

CREATE TRIGGER trg_courses_updated_at BEFORE UPDATE ON public.courses FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();


--
-- Name: teacher_feedback trg_teacher_feedback_updated_at; Type: TRIGGER; Schema: public; Owner: -
--

CREATE TRIGGER trg_teacher_feedback_updated_at BEFORE UPDATE ON public.teacher_feedback FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();


--
-- Name: users trg_users_updated_at; Type: TRIGGER; Schema: public; Owner: -
--

CREATE TRIGGER trg_users_updated_at BEFORE UPDATE ON public.users FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();


--
-- Name: admin_questions admin_questions_admin_test_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.admin_questions
    ADD CONSTRAINT admin_questions_admin_test_id_fkey FOREIGN KEY (admin_test_id) REFERENCES public.admin_tests(id) ON DELETE CASCADE;


--
-- Name: admin_questions admin_questions_section_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.admin_questions
    ADD CONSTRAINT admin_questions_section_id_fkey FOREIGN KEY (section_id) REFERENCES public.test_sections(id) ON DELETE CASCADE;


--
-- Name: admin_test_answers admin_test_answers_question_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.admin_test_answers
    ADD CONSTRAINT admin_test_answers_question_id_fkey FOREIGN KEY (question_id) REFERENCES public.admin_questions(id) ON DELETE CASCADE;


--
-- Name: admin_test_answers admin_test_answers_result_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.admin_test_answers
    ADD CONSTRAINT admin_test_answers_result_id_fkey FOREIGN KEY (result_id) REFERENCES public.admin_test_results(id) ON DELETE CASCADE;


--
-- Name: admin_test_results admin_test_results_admin_test_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.admin_test_results
    ADD CONSTRAINT admin_test_results_admin_test_id_fkey FOREIGN KEY (admin_test_id) REFERENCES public.admin_tests(id) ON DELETE CASCADE;


--
-- Name: admin_test_results admin_test_results_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.admin_test_results
    ADD CONSTRAINT admin_test_results_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: admin_tests admin_tests_category_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.admin_tests
    ADD CONSTRAINT admin_tests_category_id_fkey FOREIGN KEY (category_id) REFERENCES public.categories(id) ON DELETE SET NULL;


--
-- Name: ai_insights ai_insights_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.ai_insights
    ADD CONSTRAINT ai_insights_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: ai_usage ai_usage_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.ai_usage
    ADD CONSTRAINT ai_usage_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE SET NULL;


--
-- Name: contact_messages contact_messages_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.contact_messages
    ADD CONSTRAINT contact_messages_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE SET NULL;


--
-- Name: contact_replies contact_replies_message_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.contact_replies
    ADD CONSTRAINT contact_replies_message_id_fkey FOREIGN KEY (message_id) REFERENCES public.contact_messages(id) ON DELETE CASCADE;


--
-- Name: contact_replies contact_replies_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.contact_replies
    ADD CONSTRAINT contact_replies_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE SET NULL;


--
-- Name: course_reviews course_reviews_course_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.course_reviews
    ADD CONSTRAINT course_reviews_course_id_fkey FOREIGN KEY (course_id) REFERENCES public.courses(id) ON DELETE CASCADE;


--
-- Name: course_reviews course_reviews_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.course_reviews
    ADD CONSTRAINT course_reviews_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: courses courses_category_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.courses
    ADD CONSTRAINT courses_category_id_fkey FOREIGN KEY (category_id) REFERENCES public.categories(id) ON DELETE SET NULL;


--
-- Name: courses courses_teacher_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.courses
    ADD CONSTRAINT courses_teacher_id_fkey FOREIGN KEY (teacher_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: email_codes email_codes_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.email_codes
    ADD CONSTRAINT email_codes_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: email_reminders email_reminders_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.email_reminders
    ADD CONSTRAINT email_reminders_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: enrollments enrollments_course_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.enrollments
    ADD CONSTRAINT enrollments_course_id_fkey FOREIGN KEY (course_id) REFERENCES public.courses(id) ON DELETE CASCADE;


--
-- Name: enrollments enrollments_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.enrollments
    ADD CONSTRAINT enrollments_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: feedback feedback_course_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.feedback
    ADD CONSTRAINT feedback_course_id_fkey FOREIGN KEY (course_id) REFERENCES public.courses(id) ON DELETE CASCADE;


--
-- Name: feedback feedback_lecture_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.feedback
    ADD CONSTRAINT feedback_lecture_id_fkey FOREIGN KEY (lecture_id) REFERENCES public.lectures(id) ON DELETE SET NULL;


--
-- Name: feedback feedback_replied_by_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.feedback
    ADD CONSTRAINT feedback_replied_by_fkey FOREIGN KEY (replied_by) REFERENCES public.users(id) ON DELETE SET NULL;


--
-- Name: feedback feedback_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.feedback
    ADD CONSTRAINT feedback_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: learning_days learning_days_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.learning_days
    ADD CONSTRAINT learning_days_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: lecture_answers lecture_answers_question_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.lecture_answers
    ADD CONSTRAINT lecture_answers_question_id_fkey FOREIGN KEY (question_id) REFERENCES public.lecture_questions(id) ON DELETE CASCADE;


--
-- Name: lecture_answers lecture_answers_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.lecture_answers
    ADD CONSTRAINT lecture_answers_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: lecture_progress lecture_progress_lecture_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.lecture_progress
    ADD CONSTRAINT lecture_progress_lecture_id_fkey FOREIGN KEY (lecture_id) REFERENCES public.lectures(id) ON DELETE CASCADE;


--
-- Name: lecture_progress lecture_progress_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.lecture_progress
    ADD CONSTRAINT lecture_progress_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: lecture_questions lecture_questions_course_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.lecture_questions
    ADD CONSTRAINT lecture_questions_course_id_fkey FOREIGN KEY (course_id) REFERENCES public.courses(id) ON DELETE CASCADE;


--
-- Name: lecture_questions lecture_questions_lecture_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.lecture_questions
    ADD CONSTRAINT lecture_questions_lecture_id_fkey FOREIGN KEY (lecture_id) REFERENCES public.lectures(id) ON DELETE CASCADE;


--
-- Name: lecture_questions lecture_questions_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.lecture_questions
    ADD CONSTRAINT lecture_questions_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: lectures lectures_course_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.lectures
    ADD CONSTRAINT lectures_course_id_fkey FOREIGN KEY (course_id) REFERENCES public.courses(id) ON DELETE CASCADE;


--
-- Name: materials materials_course_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.materials
    ADD CONSTRAINT materials_course_id_fkey FOREIGN KEY (course_id) REFERENCES public.courses(id) ON DELETE CASCADE;


--
-- Name: materials materials_lecture_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.materials
    ADD CONSTRAINT materials_lecture_id_fkey FOREIGN KEY (lecture_id) REFERENCES public.lectures(id) ON DELETE SET NULL;


--
-- Name: materials materials_teacher_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.materials
    ADD CONSTRAINT materials_teacher_id_fkey FOREIGN KEY (teacher_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: notifications notifications_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.notifications
    ADD CONSTRAINT notifications_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: payments payments_course_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.payments
    ADD CONSTRAINT payments_course_id_fkey FOREIGN KEY (course_id) REFERENCES public.courses(id) ON DELETE CASCADE;


--
-- Name: payments payments_enrollment_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.payments
    ADD CONSTRAINT payments_enrollment_id_fkey FOREIGN KEY (enrollment_id) REFERENCES public.enrollments(id) ON DELETE SET NULL;


--
-- Name: payments payments_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.payments
    ADD CONSTRAINT payments_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: placement_results placement_results_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.placement_results
    ADD CONSTRAINT placement_results_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: questions questions_section_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.questions
    ADD CONSTRAINT questions_section_id_fkey FOREIGN KEY (section_id) REFERENCES public.test_sections(id) ON DELETE CASCADE;


--
-- Name: questions questions_test_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.questions
    ADD CONSTRAINT questions_test_id_fkey FOREIGN KEY (test_id) REFERENCES public.tests(id) ON DELETE CASCADE;


--
-- Name: teacher_feedback teacher_feedback_course_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.teacher_feedback
    ADD CONSTRAINT teacher_feedback_course_id_fkey FOREIGN KEY (course_id) REFERENCES public.courses(id) ON DELETE CASCADE;


--
-- Name: teacher_feedback teacher_feedback_lecture_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.teacher_feedback
    ADD CONSTRAINT teacher_feedback_lecture_id_fkey FOREIGN KEY (lecture_id) REFERENCES public.lectures(id) ON DELETE CASCADE;


--
-- Name: teacher_feedback teacher_feedback_student_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.teacher_feedback
    ADD CONSTRAINT teacher_feedback_student_id_fkey FOREIGN KEY (student_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: teacher_feedback teacher_feedback_teacher_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.teacher_feedback
    ADD CONSTRAINT teacher_feedback_teacher_id_fkey FOREIGN KEY (teacher_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: test_answers test_answers_question_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.test_answers
    ADD CONSTRAINT test_answers_question_id_fkey FOREIGN KEY (question_id) REFERENCES public.questions(id) ON DELETE CASCADE;


--
-- Name: test_answers test_answers_result_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.test_answers
    ADD CONSTRAINT test_answers_result_id_fkey FOREIGN KEY (result_id) REFERENCES public.test_results(id) ON DELETE CASCADE;


--
-- Name: test_attempts test_attempts_admin_test_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.test_attempts
    ADD CONSTRAINT test_attempts_admin_test_id_fkey FOREIGN KEY (admin_test_id) REFERENCES public.admin_tests(id) ON DELETE CASCADE;


--
-- Name: test_attempts test_attempts_test_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.test_attempts
    ADD CONSTRAINT test_attempts_test_id_fkey FOREIGN KEY (test_id) REFERENCES public.tests(id) ON DELETE CASCADE;


--
-- Name: test_attempts test_attempts_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.test_attempts
    ADD CONSTRAINT test_attempts_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: test_results test_results_test_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.test_results
    ADD CONSTRAINT test_results_test_id_fkey FOREIGN KEY (test_id) REFERENCES public.tests(id) ON DELETE CASCADE;


--
-- Name: test_results test_results_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.test_results
    ADD CONSTRAINT test_results_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: test_sections test_sections_admin_test_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.test_sections
    ADD CONSTRAINT test_sections_admin_test_id_fkey FOREIGN KEY (admin_test_id) REFERENCES public.admin_tests(id) ON DELETE CASCADE;


--
-- Name: test_sections test_sections_test_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.test_sections
    ADD CONSTRAINT test_sections_test_id_fkey FOREIGN KEY (test_id) REFERENCES public.tests(id) ON DELETE CASCADE;


--
-- Name: tests tests_course_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tests
    ADD CONSTRAINT tests_course_id_fkey FOREIGN KEY (course_id) REFERENCES public.courses(id) ON DELETE CASCADE;


--
-- Name: tests tests_lecture_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tests
    ADD CONSTRAINT tests_lecture_id_fkey FOREIGN KEY (lecture_id) REFERENCES public.lectures(id) ON DELETE SET NULL;


--
-- Name: writing_prompts writing_prompts_created_by_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.writing_prompts
    ADD CONSTRAINT writing_prompts_created_by_fkey FOREIGN KEY (created_by) REFERENCES public.users(id) ON DELETE SET NULL;


--
-- Name: writing_submissions writing_submissions_prompt_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.writing_submissions
    ADD CONSTRAINT writing_submissions_prompt_id_fkey FOREIGN KEY (prompt_id) REFERENCES public.writing_prompts(id) ON DELETE CASCADE;


--
-- Name: writing_submissions writing_submissions_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.writing_submissions
    ADD CONSTRAINT writing_submissions_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- PostgreSQL database dump complete
--

\unrestrict 6eDvUIjuyuLkihPhbXFavTgB9EFLXUv0WIpsRUeF3fB830FhRmOYkUhoa1IMGxY

