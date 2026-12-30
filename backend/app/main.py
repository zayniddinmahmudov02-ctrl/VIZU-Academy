from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.core.config import settings
from app.core.cors import ALLOWED_ORIGIN_REGEX, ALLOWED_ORIGINS
from app.core.exceptions import register_exception_handlers
from app.core.logging.logger import logger
from app.core.request_id import RequestIdMiddleware

# Authentication
from app.api.auth.router import router as auth_router
from app.api.auth.telegram_bot_login import router as telegram_bot_login_router
from app.api.auth.phone_verification import router as phone_verification_router
from app.api.auth.sms_callback import router as sms_callback_router
from app.api.auth.telegram_webhook import router as telegram_verification_webhook_router
from app.api.admin.phone_verification_router import router as admin_phone_verification_router

# Users
from app.api.users.router import router as users_router

# Learning
from app.api.languages.router import router as languages_router
from app.api.courses.router import router as courses_router
from app.api.modules.router import router as modules_router
from app.api.lessons.router import router as lessons_router
from app.api.videos.router import router as videos_router
from app.api.video_progress.router import router as video_progress_router
from app.api.vocabularies.router import router as vocabularies_router
from app.api.readings.router import router as readings_router
from app.api.reading_question import router as reading_question_router
from app.api.reading_option import router as reading_option_router
from app.api.grammar import router as grammar_router
from app.api.listening import router as listening_router
from app.api.writing import router as writing_router
from app.api.speaking import router as speaking_router

# Student
from app.api.student_progress import (
    router as student_progress_router,
)
from app.api.student_writing import (
    router as student_writing_router,
)
from app.api.student_speaking import (
    router as student_speaking_router,
)
from app.api.student_quiz import (
    router as student_quiz_router,
)

# Quiz
from app.api.quiz import router as quiz_router
from app.api.quiz_question import (
    router as quiz_question_router,
)
from app.api.quiz_option import (
    router as quiz_option_router,
)

# Homework
from app.api.homework import (
    router as homework_router,
)

# Books
from app.api.b1_book import router as b1_book_router
from app.api.books.router import router as books_router

# Account deletion requests (Google Play)
from app.api.account.router import router as account_router

# Notifications
from app.api.notifications import (
    router as notifications_router,
)

# Daily study reminders (Web Push / Android app)
from app.api.reminders import router as reminders_router

# Enrollment
from app.api.enrollment import (
    router as enrollment_router,
)

# Certificate
from app.api.v1.certificate.router import (
    router as certificate_router,
)

# Assessment Engine (universal — Course + Preparation + Mock Test)
from app.api.assessment_engine.router import (
    router as assessment_engine_router,
)

# Payment
from app.api.payment import (
    router as payment_router,
)

# Dashboard
from app.api.dashboard import (
    router as dashboard_router,
)

# Exam
from app.api.exam import (
    router as exam_router,
)
from app.api.exam.provider_router import router as exam_provider_router

# Media Library
from app.api.media_library.router import router as media_library_router

# Mock Exam System
from app.api.mock_exam.hierarchy_router import router as mock_exam_hierarchy_router
from app.api.mock_exam.content_router import router as mock_exam_content_router
from app.api.mock_exam.attempt_router import router as mock_exam_attempt_router
from app.api.mock_exam.analytics_router import router as mock_exam_analytics_router
from app.api.mock_exam.public_router import router as mock_exam_public_router
from app.api.mock_exam.goethe_a1_router import admin_router as goethe_a1_admin_router
from app.api.mock_exam.goethe_a1_router import router as goethe_a1_router
from app.api.mock_exam.goethe_a2_router import admin_router as goethe_a2_admin_router
from app.api.mock_exam.goethe_a2_router import router as goethe_a2_router
from app.api.mock_exam.goethe_b1_router import admin_router as goethe_b1_admin_router
from app.api.mock_exam.goethe_b1_router import router as goethe_b1_router
from app.api.mock_exam.multilevel_exam_router import admin_router as multilevel_exam_admin_router
from app.api.mock_exam.multilevel_exam_router import router as multilevel_exam_router
from app.api.audio_files.router import files_router as audio_files_router
from app.api.audio_files.router import slots_router as multilevel_audio_router
from app.api.audio_files.router import stream_router as multilevel_audio_stream_router
from app.api.medien.admin_router import router as medien_admin_router
from app.api.medien.router import router as medien_router

# VIZU-Multilevel (standalone free level-check — see the model's
# own docstring)
from app.api.vizu_multilevel.router import legacy_router as vizu_mock_legacy_router
from app.api.vizu_multilevel.router import router as vizu_multilevel_router

# Werbung-Banner (dashboard advertisements)
from app.api.advertisements.router import admin_router as admin_advertisements_router
from app.api.advertisements.router import router as advertisements_router

# Achievements / medals (student view + admin CMS)
from app.api.achievements.router import admin_router as admin_achievements_router
from app.api.achievements.router import router as achievements_router

# Admin notifications (broadcasts)
from app.api.admin.notifications_router import router as admin_notifications_router
from app.api.admin.public_statistics_router import router as admin_public_statistics_router
from app.api.admin.stats_router import router as admin_stats_router
from app.api.dictionary import router as dictionary_router
from app.api.study_groups import router as study_groups_router
from app.api.video_rooms import router as video_rooms_router

# My Teacher marketplace: catalog, profiles, courses + enrollment, reviews, free special lessons
from app.api.teacher_market import admin_router as admin_teacher_market_router
from app.api.teacher_market import router as my_teacher_router
from app.api.teacher_market import special_router as special_lessons_router
from app.api.teacher_market import teacher_router as teacher_market_router
from app.api.online_courses import admin_router as admin_online_courses_router
from app.api.online_courses import router as online_courses_router
from app.api.global_chat import admin_router as admin_global_chat_router
from app.api.global_chat import router as global_chat_router

# Upload
from app.api.upload import (
    router as upload_router,
)

# Admin
from app.api.admin import (
    router as admin_router,
)
from app.api.admin.users_router import (
    router as admin_users_router,
)
from app.api.admin.vizu_pay_router import (
    router as admin_vizu_pay_router,
)
from app.api.admin.videos_router import (
    router as admin_videos_router,
)
from app.api.admin.media_management_router import (
    router as admin_media_management_router,
)
from app.api.admin.hoeren_a1_router import (
    router as admin_hoeren_a1_router,
)
from app.api.admin.loesung_router import (
    router as admin_loesung_router,
)
from app.api.admin.zertifikate_router import (
    router as admin_zertifikate_router,
)
from app.api.v1.certificate.me_router import (
    router as my_certificates_router,
)
from app.api.admin.vizu_multilevel_router import (
    router as admin_vizu_multilevel_router,
)
from app.api.admin.books_router import (
    router as admin_books_router,
)
from app.api.admin.teacher_assignments_router import (
    router as admin_teacher_assignments_router,
)
from app.api.admin.page_management_router import (
    router as admin_page_management_router,
)

# Teacher Panel
from app.api.teacher import router as teacher_router
from app.api.teacher.exams_router import router as teacher_exams_router
from app.api.teacher.panel_router import kontroll_router as teacher_kontroll_router
from app.api.teacher.panel_router import router as teacher_panel_router
from app.api.admin.team_router import router as admin_team_router
from app.api.activity import router as activity_router
from app.api.public_statistics.router import router as public_statistics_router
from app.api.site_stats.router import router as site_stats_router
from app.api.ai_teacher.router import router as ai_teacher_router
from app.api.ai_teacher.admin_knowledge_router import router as admin_ai_teacher_knowledge_router
from app.api.teacher_questions.router import router as teacher_questions_router
from app.api.teacher_questions.router import staff_router as teacher_questions_staff_router

# VIZU Pay
from app.api.vizu_pay import (
    router as vizu_pay_router,
)

# Lesson skills (Lesen / Hören tests, AI-evaluated Schreiben / Sprechen)
from app.api.lesson_skills import admin_router as admin_lesson_skills_router
from app.api.lesson_skills import router as lesson_skills_router

# LMS A1-C1: Claude/JSON content import
from app.api.content_import import router as content_import_router

# VIZU LMS (A1-C1 course system): student + admin API
from app.api.lms import admin_router as admin_lms_router
from app.api.lms import router as lms_router

# VIZU DEUTSCH BATTLE (picture-vocabulary battles) + Game Management admin
from app.api.battle import admin_router as admin_battle_router
from app.api.battle import router as battle_router

# VIZU Dame (online checkers) + admin
from app.api.games import admin_router as admin_games_router
from app.api.games import crossword_admin_router as crossword_admin_games_router
from app.api.games import crossword_router as crossword_games_router
from app.api.games import router as games_router

# VIZU Coin (wallet, VC purchases, coin shop, cash-out gate) + VIZU Economy admin
from app.api.coin.admin import router as admin_coin_router
from app.api.coin.student import coin_router, shop_router as coin_shop_router, wallet_router

# VIZU DEUTSCH mobile app (Android APK releases, download page data) + App Management admin
from app.api.app_releases import admin_router as admin_app_releases_router
from app.api.app_releases import router as app_releases_router

# Health
from app.api.health import (
    router as health_router,
)


@asynccontextmanager
async def _lifespan(_app):
    # AI subtitle jobs of Medienwelt films and the song metadata queue continue after a restart (never blocks the start)
    from app.core import stall_watch
    from app.services.medien import song_processing, subtitle_jobs
    from app.services.mock_exam import multilevel_ai
    from app.services.teacher_market import scheduler as special_lesson_scheduler

    subtitle_jobs.on_startup()
    song_processing.on_startup()
    # free special lessons: close rooms at their 90-minute limit, open-window / reminder notifications
    special_lesson_scheduler.on_startup()
    # Multilevel Modelltest: AI grading of Schreiben / Sprechen (one worker over all processes, advisory lock)
    multilevel_ai.on_startup()
    # a worker that stops responding writes its stacks to the journal (uvicorn would only say "Child process died")
    if settings.APP_ENV != "test":
        stall_watch.start()
    yield


app = FastAPI(
    lifespan=_lifespan,
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    # off in production unless API_DOCS_ENABLED=true (see Settings.API_DOCS)
    docs_url="/docs" if settings.API_DOCS else None,
    redoc_url="/redoc" if settings.API_DOCS else None,
    openapi_url="/openapi.json" if settings.API_DOCS else None,
)

register_exception_handlers(app)

# Configuration check at startup — logs the setting NAME only, never a value.
if not settings.SUPER_ADMIN_VERIFICATION_PASSWORD:
    logger.error("SUPER_ADMIN_VERIFICATION_PASSWORD is not set: Super Admin verification is disabled until it is configured.")

# ==================================================
# CORS
# ==================================================

app.add_middleware(
    CORSMiddleware,
    # Local dev origins are always allowed (any port) via the regex below.
    # Production frontend domain(s) come from CORS_ALLOWED_ORIGINS in the
    # environment — never hardcoded, since a frontend served from a real
    # domain would otherwise be silently rejected by the browser's CORS
    # check on every API call.
    #
    # Sourced from app.core.cors so the exception handlers (which
    # CORSMiddleware does NOT wrap) can apply the exact same allow-list to
    # error responses — see core/cors.py for why that matters.
    allow_origins=ALLOWED_ORIGINS,
    allow_origin_regex=ALLOWED_ORIGIN_REGEX.pattern,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"],
)

# Added after CORS = outermost user middleware: every response, including
# CORS preflights and error responses, carries X-Request-ID.
app.add_middleware(RequestIdMiddleware)

# ==================================================
# ROUTERS
# ==================================================
#
# Phase 5.4 — Enterprise API Standardization. Every router below is
# mounted TWICE:
#
#   1. At its original bare prefix (e.g. /auth) — preserved, unchanged,
#      for backward compatibility. Nothing that already depends on these
#      paths (direct-to-backend callers bypassing the public gateway,
#      external integrations, etc.) breaks.
#   2. Under /api/v1 (e.g. /api/v1/auth) — the new, official, standardized
#      API surface. This is what nginx's API Gateway proxies and what all
#      frontend code now calls. /api/v1/certificates already used this
#      pattern from the start; every router now follows the same rule,
#      with no exceptions.
#
# Both mounts point at the exact same router object — no endpoint, path
# operation, or business logic is duplicated or diverges between them.

_ALL_ROUTERS = [
    auth_router,
    telegram_bot_login_router,
    phone_verification_router,
    telegram_verification_webhook_router,
    sms_callback_router,
    admin_phone_verification_router,
    users_router,
    languages_router,
    courses_router,
    modules_router,
    lessons_router,
    videos_router,
    video_progress_router,
    vocabularies_router,
    readings_router,
    reading_question_router,
    reading_option_router,
    grammar_router,
    listening_router,
    writing_router,
    speaking_router,
    student_progress_router,
    student_writing_router,
    student_speaking_router,
    student_quiz_router,
    quiz_router,
    quiz_question_router,
    quiz_option_router,
    homework_router,
    books_router,
    notifications_router,
    reminders_router,
    account_router,
    enrollment_router,
    payment_router,
    dashboard_router,
    exam_router,
    exam_provider_router,
    media_library_router,
    mock_exam_hierarchy_router,
    mock_exam_content_router,
    mock_exam_attempt_router,
    mock_exam_analytics_router,
    mock_exam_public_router,
    multilevel_exam_router,
    multilevel_exam_admin_router,
    goethe_a1_router,
    goethe_a1_admin_router,
    goethe_a2_router,
    goethe_a2_admin_router,
    goethe_b1_router,
    goethe_b1_admin_router,
    audio_files_router,
    multilevel_audio_router,
    multilevel_audio_stream_router,
    medien_router,
    medien_admin_router,
    vizu_multilevel_router,
    vizu_mock_legacy_router,
    advertisements_router,
    admin_advertisements_router,
    achievements_router,
    admin_achievements_router,
    admin_notifications_router,
    dictionary_router,
    study_groups_router,
    video_rooms_router,
    global_chat_router,
    admin_global_chat_router,
    upload_router,
    admin_router,
    admin_users_router,
    admin_stats_router,
    admin_public_statistics_router,
    admin_vizu_pay_router,
    admin_videos_router,
    admin_media_management_router,
    admin_hoeren_a1_router,
    admin_loesung_router,
    admin_zertifikate_router,
    my_certificates_router,
    admin_vizu_multilevel_router,
    admin_books_router,
    admin_teacher_assignments_router,
    admin_page_management_router,
    teacher_router,
    teacher_panel_router,
    teacher_kontroll_router,
    teacher_exams_router,
    admin_team_router,
    activity_router,
    site_stats_router,
    public_statistics_router,
    ai_teacher_router,
    admin_ai_teacher_knowledge_router,
    teacher_questions_router,
    teacher_questions_staff_router,
    vizu_pay_router,
    assessment_engine_router,
    lesson_skills_router,
    b1_book_router,
    admin_lesson_skills_router,
    content_import_router,
    lms_router,
    admin_lms_router,
    battle_router,
    admin_battle_router,
    games_router,
    admin_games_router,
    crossword_games_router,
    crossword_admin_games_router,
    wallet_router,
    coin_router,
    coin_shop_router,
    admin_coin_router,
    app_releases_router,
    admin_app_releases_router,
    my_teacher_router,
    special_lessons_router,
    teacher_market_router,
    admin_teacher_market_router,
    online_courses_router,
    admin_online_courses_router,
    health_router,
]

# Order matters for speed: Starlette tries the routes one after the other and ~99 % of the traffic uses /api/v1, so those mounts come first
# (2026-12-08: with the ~1 200 bare routes in front, every /api/v1 request spent ~6 ms of CPU just on route matching). No path of the bare
# mounts can match a /api/v1 path or the other way round, so the order changes no behaviour.

# 1. Standardized /api/v1 mounts — the official API surface going forward.
# certificate_router has never had a bare mount — /api/v1/certificates was
# always its only address, already compliant with the standard.
app.include_router(certificate_router, prefix=settings.API_V1_PREFIX)

for _router in _ALL_ROUTERS:
    app.include_router(_router, prefix=settings.API_V1_PREFIX)

# 2. Legacy bare mounts — preserved exactly as before.
for _router in _ALL_ROUTERS:
    app.include_router(_router)

# Startup guard: the attempt API must be reachable at both the current and the
# legacy (pre-rename) address, otherwise fail fast instead of 404ing in prod.
from starlette.routing import Match  # noqa: E402


def _route_exists(method: str, path: str) -> bool:
    scope = {"type": "http", "method": method, "path": path, "root_path": "", "query_string": b"", "headers": []}
    return any(route.matches(scope)[0] == Match.FULL for route in app.router.routes)


for _path in (
    "/api/v1/vizu-multilevel/attempts",
    "/api/v1/vizu-mock/attempts",
    "/api/v1/vizu-multilevel/hoeren/tasks",
    "/api/v1/vizu-mock/hoeren/tasks",
):
    for _method in ("GET", "POST") if _path.endswith("/attempts") else ("GET",):
        assert _route_exists(_method, _path), f"missing route {_method} {_path}"

# ==================================================
# STATIC FILES
# ==================================================

app.mount(
    "/uploads",
    StaticFiles(
        directory="uploads",
    ),
    name="uploads",
)

# ==================================================
# ROOT
# ==================================================

@app.get("/")
def root():

    return {
        "status": "running",
        "application": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "environment": settings.APP_ENV,
    }