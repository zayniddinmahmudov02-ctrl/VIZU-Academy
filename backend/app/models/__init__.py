from .base import Base

# Identity
from .user import User
from .refresh_token import RefreshToken

# Learning
from .course import Course
from .module import Module
from .lesson import Lesson

# Learning Content
from .video import Video
from .video_progress import VideoProgress
from .video_upload_session import VideoUploadSession
from .vocabulary import Vocabulary, VocabularyUserWord
from .grammar import Grammar
from .reading import Reading
from .reading_question import ReadingQuestion
from .reading_option import ReadingOption
from .listening import Listening
from .writing import Writing
from .speaking import Speaking
from .quiz import Quiz
from .quiz_question import QuizQuestion
from .quiz_option import QuizOption
from .homework import Homework
from .homework_submission import HomeworkSubmission
from .book import Book

# Student
from .student_progress import StudentProgress
from .student_quiz import StudentQuiz
from .student_writing import StudentWriting, StudentWritingVersion
from .student_speaking import StudentSpeaking
from .enrollment import Enrollment
from .teacher_assignment import TeacherAssignment
from .vizu_multilevel_attempt import VizuMultilevelAttempt
from .vizu_multilevel_content import VizuMultilevelAnswer, VizuMultilevelOption, VizuMultilevelQuestion, VizuMultilevelTask
from .vizu_multilevel_audio import VizuMultilevelAudio
from .vizu_multilevel_writing import (
    VizuMultilevelWritingCriterionScore,
    VizuMultilevelWritingRubricCriterion,
    VizuMultilevelWritingSubmission,
    VizuMultilevelWritingTask,
)
from .vizu_multilevel_speaking import VizuMultilevelSpeakingSubmission, VizuMultilevelSpeakingTask
from .vizu_multilevel_discarded import VizuMultilevelDiscardedAttempt
from .advertisement import Advertisement, AdvertisementEvent
from .auth_rate_limit_event import AuthRateLimitEvent
from .phone_verification_challenge import PhoneVerificationChallenge
from .phone_verification_override import PhoneVerificationOverride
from .telegram_login import TelegramLogin
from .lesson_skill import (
    AiEvaluation,
    LessonSkillAttempt,
    ListeningOption,
    ListeningQuestion,
    SkillExercise,
    SkillExerciseOption,
    SkillExerciseQuestion,
)
from .content_import import ContentImport
from .app_setting import AppSetting
from .answer_key_review import AnswerKeyReview
from .listening_audio_track import ListeningAudioTrack
from .listening_audio_archive import ListeningAudioArchive
from .a2_audio_asset import A2AudioAsset
from .a2_audio_transcript import A2AudioTranscript
from .learning_activity import LearningActivity
from .achievement import Achievement, AchievementCategory, UserAchievement
from .mock_reward import MockRewardEntitlement, MockRewardEvent, MockRewardRule
from .broadcast_notification import BroadcastNotification, BroadcastNotificationRead
from .lms import LearningResource, LessonCompetency, StudentCompetencyProgress
from .dictionary import DictionaryEntry, DictionaryUserWord
from .study_group import (
    StudyGroup,
    StudyGroupAnnouncement,
    StudyGroupAuditLog,
    StudyGroupCourse,
    StudyGroupJoinCode,
    StudyGroupMember,
    StudyGroupMessage,
    StudyGroupTask,
)
from .group_level_access import StudyGroupLevelAccess
from .video_room import VideoRoom, VideoRoomEvent, VideoRoomParticipant
from .video_invitation import VideoRoomInvitation, VideoRoomInvitee
from .teacher_profile import TeacherProfile
from .teacher_market import (
    SpecialLesson,
    SpecialLessonSignup,
    TeacherCertificate,
    TeacherCourse,
    TeacherCourseEnrollment,
    TeacherCourseInterest,
    TeacherCourseMaterial,
    TeacherReview,
    TeacherReviewReport,
)
from .student_activity import StudentActivityEvent, StudentSession
from .global_chat import (
    GlobalChatMessage,
    GlobalChatMessageEdit,
    GlobalChatModerationAction,
    GlobalChatRead,
    GlobalChatRestriction,
)
from .checkers import (
    CheckersMatch,
    CheckersMove,
    CheckersPlayer,
    CheckersQueue,
    CheckersRatingHistory,
    CheckersReport,
    CheckersSetting,
    CheckersWord,
)
from .crossword import (
    CrosswordAttempt,
    CrosswordAudioTrack,
    CrosswordProgress,
    CrosswordRoom,
    CrosswordSetting,
    CrosswordWord,
)
from .dialog import (
    DialogAttempt,
    DialogPronunciationAssessment,
    DialogProgress,
    DialogSession,
    DialogSetting,
    DialogTopic,
    DialogTurn,
)
from .coin import (
    CoinActivityProgress,
    CoinVcOffer,
    CoinAdminPermission,
    CoinAuditLog,
    CoinExchangeRate,
    CoinFeatureSetting,
    CoinLedgerAccount,
    CoinLedgerEntry,
    CoinLedgerTransaction,
    CoinPackage,
    CoinPaymentEvent,
    CoinPayoutAccount,
    CoinPurchaseOrder,
    CoinReconciliationRun,
    CoinRedemptionItem,
    CoinRedemptionPayout,
    CoinRedemptionRequest,
    CoinRewardEvent,
    CoinRewardRule,
    CoinRiskFlag,
    CoinShopOrder,
    CoinShopProduct,
    CoinUserItem,
    CoinWallet,
)
from .battle import (
    BattleAnswer,
    BattleImage,
    BattleMatch,
    BattlePointsLedger,
    BattleProfile,
    BattleQuestion,
    BattleTheme,
    BattleWord,
)
from .app_release import AppRelease

# Daily study reminders
from .reminder import PushSubscription, ReminderSetting, ReminderSend

# Certificate
from .certificate import Certificate

# Assessment
from .exam_provider import ExamProvider
from .exam import Exam
from .exam_part import ExamPart
from .exam_session import ExamSession
from .language import Language
from .language_settings import LanguageSettings
from .user_language import UserLanguage
# Payment
from .payment.payment import Payment

# Admin / User Management
from .user_tag import UserTag
from .login_history import LoginHistory
from .audit_log import AuditLog
from .managed_page import ManagedPage, ManagedPageAudit

# VIZU Pay
from .promo_code import PromoCode
from .promo_code_redemption import PromoCodeRedemption
from .promo_code_request import PromoCodeRequest
from .course_package import CoursePackage
from .audio_file import AudioFile
from .medien import (BookPaymentRequest, Film, FilmRendition, FilmSubtitle, FilmSubtitleJob, MediaBook, MediaBookTrack, MediaCategory, MediaPlayerPrefs, MediaPlayHistory,
                     MediaProgress, MediaPurchase, Playlist, PlaylistSong, Song, UserFavoriteSong)
from .subscription_order import SubscriptionOrder
from .payment_transaction import PaymentTransaction
from .user_entitlement import UserEntitlement
from .ai_teacher import AiTeacherMessage, AiTeacherUsage
from .ai_teacher_voice import AiTeacherVoiceUsage
from .teacher_question import TeacherQuestion, TeacherQuestionReply

# Media Library
from .media_asset import MediaAsset

# Mock Exam System
from .certification_provider import CertificationProvider
from .mock_exam_level import MockExamLevel
from .model_test import ModelTest
from .kompetenz import Kompetenz
from .teil import Teil
from .reading_content import ReadingContent
from .listening_content import ListeningContent
from .writing_task import WritingTask
from .speaking_task import SpeakingTask
from .mock_question import MockQuestion
from .mock_question_option import MockQuestionOption
from .mock_test_attempt import MockTestAttempt
from .mock_attempt_section import MockAttemptSection
from .mock_speaking_teil_score import MockSpeakingTeilScore
from .mock_question_answer import MockQuestionAnswer
from .mock_writing_submission import MockWritingSubmission
from .mock_speaking_submission import MockSpeakingSubmission

# Assessment Engine (universal — Course + Preparation + Mock Test)
from .assessment import Assessment
from .assessment_section import AssessmentSection
from .assessment_task import AssessmentTask
from .task_question import TaskQuestion
from .task_option import TaskOption
from .assessment_attempt import AssessmentAttempt
from .task_attempt import TaskAttempt
from .answer import Answer
from .section_result import SectionResult
from .assessment_result import AssessmentResult
from .task_audio import TaskAudio
from .writing_rubric_criterion import WritingRubricCriterion
from .writing_submission import WritingSubmission
from .writing_evaluation import WritingEvaluation
from .speaking_submission import SpeakingSubmission
from .speaking_evaluation import SpeakingEvaluation

# Notifications
from .notification import Notification
from .lesson_feedback import LessonFeedback
from .b1_book import B1BookAnswers
from .account_deletion_request import AccountDeletionRequest


__all__ = [
    "Base",

    # Identity
    "User",
    "RefreshToken",

    # Learning
    "Course",
    "Module",
    "Lesson",

    # Learning Content
    "Video",
    "VideoProgress",
    "VideoUploadSession",
    "Vocabulary",
    "VocabularyUserWord",
    "Grammar",
    "Reading",
    "ReadingQuestion",
    "ReadingOption",
    "Listening",
    "A2AudioAsset",
    "Writing",
    "Speaking",
    "Quiz",
    "QuizQuestion",
    "QuizOption",
    "Homework",
    "HomeworkSubmission",
    "Book",

    # Student
    "StudentProgress",
    "StudentQuiz",
    "StudentWriting",
    "StudentWritingVersion",
    "StudentSpeaking",
    "Enrollment",
    "TeacherAssignment",

    # Certificate
    "Certificate",

    # Assessment
    "ExamProvider",
    "Exam",
    "ExamPart",
    "ExamSession",
    "Language",
    "LanguageSettings",
    "UserLanguage",
    # Payment
    "Payment",

    # Admin / User Management
    "UserTag",
    "LoginHistory",
    "AuditLog",
    "ManagedPage",
    "ManagedPageAudit",

    # VIZU Pay
    "PromoCode",
    "PromoCodeRedemption",
    "PromoCodeRequest",
    "CoursePackage",
    "AudioFile",
    "BookPaymentRequest", "Film", "FilmRendition", "FilmSubtitle", "MediaBook", "MediaBookTrack", "MediaCategory", "MediaPlayerPrefs", "MediaPlayHistory", "MediaProgress",
    "MediaPurchase", "Playlist", "PlaylistSong", "Song", "UserFavoriteSong",
    "SubscriptionOrder",
    "PaymentTransaction",
    "VideoRoomInvitation", "VideoRoomInvitee",
    "UserEntitlement",

    # Media Library
    "MediaAsset",

    # Mock Exam System
    "CertificationProvider",
    "MockExamLevel",
    "ModelTest",
    "Kompetenz",
    "Teil",
    "ReadingContent",
    "ListeningContent",
    "WritingTask",
    "SpeakingTask",
    "MockQuestion",
    "MockQuestionOption",
    "MockTestAttempt",
    "MockAttemptSection",
    "MockSpeakingTeilScore",
    "MockQuestionAnswer",
    "MockWritingSubmission",
    "MockSpeakingSubmission",

    # Assessment Engine
    "Assessment",
    "AssessmentSection",
    "AssessmentTask",
    "TaskQuestion",
    "TaskOption",
    "AssessmentAttempt",
    "TaskAttempt",
    "Answer",
    "SectionResult",
    "AssessmentResult",
    "TaskAudio",
    "WritingRubricCriterion",
    "WritingSubmission",
    "WritingEvaluation",
    "SpeakingSubmission",
    "SpeakingEvaluation",

    # Notifications
    "Notification",

    # Mobile app
    "AppRelease",

    # Daily study reminders
    "PushSubscription",
    "ReminderSetting",
    "ReminderSend",

    # Sign-in through the Telegram bot
    "TelegramLogin",
]