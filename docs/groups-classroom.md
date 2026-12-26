# Groups & Classroom — arxitektura va hisobot

Sana: 2026-11-21 · Holat: **production'da ishlaydi.** Guruh video darslari (LiveKit) alohida hujjatda: [`group-video-lessons.md`](group-video-lessons.md).

## 1. Audit natijasi — nima qayta ishlatildi

| Ehtiyoj | Mavjud manba (qayta ishlatildi) |
|---|---|
| Rollar | `users.role`: STUDENT, TEACHER, SUPER_ADMIN (+ staff rollari); teacher paneli `/teacher` (TEACHER, SUPER_ADMIN) |
| Dars progressi | `student_progress`: lesson_completed, completed_at, last_activity_at, total_score (0–100), competencies_* |
| Yo‘nalishlar (Lesen, Hören …) | `student_competency_progress` + `lesson_competencies` |
| Topshiriqlar va baholar | `student_writings`, `student_speakings`, `homework_submissions`. Statuslar: DRAFT / SUBMITTED / EVALUATING / NEEDS_REVISION / GRADED; score, feedback, reviewed_at |
| Deadline | `writings.closes_at` (mavjud bo‘lsa) |
| Baholash | Mavjud `StudentWritingService` / `StudentSpeakingService` / `HomeworkSubmissionService` va `/teacher/{writing,speaking,homework}/{id}/grade` endpointlari |
| Audio tinglash | Mavjud `/speakings/submissions/{id}/audio` |
| Bildirishnomalar | Mavjud `notifications` jadvali (`link_path` bilan) |
| Rate limit | Mavjud `auth_rate_limit_events` jadvali (identifikator va IP faqat HMAC hash ko‘rinishida) |
| Real-time | WebSocket yo‘q, shuning uchun chat **polling** bilan ishlaydi: 5 soniyada `?after=`, sahifa ko‘rinmayotganda to‘xtaydi |

Ikkinchi, parallel progress yoki baholash tizimi yaratilmadi.

## 2. Yangi jadvallar (migratsiya `b7e3d9a2c5f1`, down: `d4b8e2f6a9c1`)

Faqat guruhga oid ma’lumotlar saqlanadi; mavjud jadvallar o‘zgarmaydi.

| Jadval | Mazmuni |
|---|---|
| `study_groups` | nomi, tavsifi, teacher_id, daraja, turi (online/offline/hybrid), holati (active/paused/archived/blocked), sanalar, sig‘imi, chat rejimi (open/teacher_only/closed), oxirgi faollik |
| `study_group_courses` | guruh ↔ kurs (`UNIQUE(group, course)`). Bu **enrollment emas** |
| `study_group_members` | `UNIQUE(group_id, user_id)`; rol (teacher/student), holat (active/removed/left), can_post, last_read_at (o‘qilmagan xabarlar uchun) |
| `study_group_join_codes` | taklif havolasi (jadval nomi eski): faqat `code_hash` = sha256(token) (unique); holat, expires_at, max_uses, use_count, revoked_at. 2026-12-26 gacha yaratilgan kod qatorlari hech narsa ochmaydi |
| `study_group_messages` | matn, pin; moderatsiyada qator saqlanadi (deleted_at/by), matn yashiriladi |
| `study_group_announcements` | sarlavha, matn, pin, arxiv |
| `study_group_tasks` | guruh uchun dars-vazifa + `due_at`. Bajarilgan-bajarilmagani LMS'dan o‘qiladi |
| `study_group_audit_logs` | kim, nima, qachon. Kod, token yoki parol yozilmaydi |

Video dars jadvallari (`video_rooms`, `video_room_participants`, `video_room_events`, migratsiya `b7e4c2a9d6f1`) guruh jadvallarini o‘zgartirmaydi: [`group-video-lessons.md`](group-video-lessons.md).

Indekslar: o‘qituvchi+holat, a’zo+holat, xabarlar (group_id, created_at), e’lonlar, audit.

**Guruhni o‘chirish (2026-12-26):** guruh o‘qituvchisi (bloklangan guruhni ham) yoki SUPER_ADMIN `DELETE /groups/{id}` bilan butunlay o‘chiradi. FK cascade bilan a’zolar, havola, chat, e’lonlar, vazifalar, daraja oynalari (guruh ochgan video kurslar yopiladi) va video darslar o‘chadi; jonli dars xonasi LiveKit'da yopiladi. Dars progressi va topshiriqlar LMS jadvallarida qoladi. O‘quvchisi bor online kurs guruhi o‘chirilmaydi (409 `group_has_course_students`). Har bir o‘chirish `audit_logs` ga `study_group_deleted` bo‘lib yoziladi. Bloklangan guruhlarni ommaviy o‘chirish: `python -m app.scripts.blocked_groups_delete plan`, keyin `apply --confirm <plan id> --backup-dir <dir>` (avval JSON nusxa).

## 3. Ruxsatlar (hammasi backend'da, `app/services/study_groups/access.py`)

- **Boshqarish:** guruh o‘qituvchisi yoki SUPER_ADMIN. Bloklangan guruhni faqat SUPER_ADMIN o‘zgartiradi.
- **Ko‘rish:** boshqaruvchilar va guruhning faol a’zolari. Qolgan hamma uchun javob **404** bo‘ladi (403 emas), toki begona guruhning mavjudligi ham bilinmasin.
- **So‘rov tanasi:** `extra="forbid"`, ya’ni `user_id`, `role` kabi maydonlar rad etiladi. `teacher_id` faqat SUPER_ADMIN uchun qabul qilinadi.
- **Baholash:** mavjud qoida (`TeacherAssignment`) o‘zgarmadi. Unga **qo‘shimcha** shart qo‘shildi (`scope.py`): talaba o‘qituvchining (bloklanmagan) guruhida faol a’zo bo‘lsa va guruh shu kursga bog‘langan bo‘lsa, ruxsat beriladi. Talaba guruhdan chiqsa, ruxsat ham yo‘qoladi.
- **Kursga kirish:** guruhga qo‘shilish pullik kursni ochmaydi. Darsga kirish mavjud `ensure_lesson_open` va enrollment qoidalari bilan boshqariladi.

## 4. Taklif havolasi xavfsizligi

- Guruhga o‘zi qo‘shilishning yagona yo‘li — havola `/group-invite/<token>`; faqat tizimga kirgan foydalanuvchi ocha oladi (kirmagan bo‘lsa login / ro‘yxatdan o‘tishdan keyin shu sahifaga qaytadi). Qo‘shilish kodi olib tashlangan (2026-12-26).
- Token = HMAC(`SECRET_KEY`, havola qatori id), 43 belgi; bazada faqat sha256(token). Boshqaruvchi havolani istalgan vaqtda qayta ko‘radi (guruh sahifasi); yangi havola yaratilsa eskisi bekor bo‘ladi.
- To‘xtatish / faollashtirish, bekor qilish, amal qilish muddati, foydalanish limiti va guruh sig‘imi tekshiriladi. Qo‘shilish paytida guruh qatori qulflanadi (`SELECT … FOR UPDATE`).
- Noto‘g‘ri havolaga cheklov: 15 daqiqada foydalanuvchiga 10 ta, IP'ga 30 ta urinish; keyin 429. Token so‘rov tanasida yuboriladi (URL log'iga tushmaydi).
- Video dars ichida („Taklif qilish“ tugmasi, faqat host) shu darsga alohida havola beriladi: [`group-video-lessons.md`](group-video-lessons.md).

## 5. Monitoring — hisoblash qoidalari (`progress.py`)

**Guruh vazifasining talaba bo‘yicha holati**, ustuvorlik tartibida:

1. `needs_revision` — biror topshirig‘i tuzatishga qaytarilgan;
2. `under_review` — tekshirilmoqda;
3. `completed` yoki `completed_late` — dars tugatilgan; agar tugatilgan vaqt `due_at` dan keyin bo‘lsa, `completed_late`;
4. `overdue` — muddat o‘tgan, ish topshirilmagan;
5. `in_progress` — boshlangan;
6. `not_started` — boshlanmagan.

**Dashboard ko‘rsatkichlari:**

- talabalar soni, faollar (oxirgi 7 kun ichida faollik);
- topshirilgan / bajarilmagan / kechiktirilgan / tekshirilayotgan vazifalar;
- o‘qituvchi tekshiruvini kutayotgan ishlar;
- o‘rtacha dars bali (`total_score`, faqat tugatilgan darslar bo‘yicha);
- o‘rtacha baho (faqat baholangan ishlar bo‘yicha);
- umumiy progress.

Ma’lumot bo‘lmasa, qiymat `null` (UI'da „—“) bo‘ladi; sun’iy foiz yoki baho ko‘rsatilmaydi.

**Samaradorlik:** guruh ma’lumoti o‘zgarmas sondagi so‘rovlar bilan yuklanadi (N+1 yo‘q). Talabalar jadvali filtr, saralash va sahifalash bilan serverda hisoblanadi.

## 6. API (`/api/v1/groups`, barchasi login talab qiladi)

| Kim | Endpointlar |
|---|---|
| Talaba | `GET /my`, `POST /invite/preview`, `POST /invite/accept`, `POST /{id}/leave`, `GET /{id}/me` |
| A’zo / boshqaruvchi | `GET /{id}`, `GET /{id}/members`, `GET,POST /{id}/messages`, `POST /{id}/read`, `GET /{id}/announcements`, `GET /{id}/lessons` |
| O‘qituvchi | `GET /options`, `GET /teaching`, `POST /`, `PATCH /{id}`, `DELETE /{id}`, `POST,PATCH /{id}/invite-link`, `PATCH /{id}/members/{uid}`, `PATCH /{id}/messages/{mid}`, `PUT /{id}/chat`, `POST,PATCH /{id}/announcements…`, `PUT /{id}/tasks`, `DELETE /{id}/tasks/{tid}`, `GET /{id}/tasks`, `GET /{id}/dashboard`, `GET /{id}/students`, `GET /{id}/students/{sid}`, `GET /{id}/audit` |
| SUPER_ADMIN | `GET /admin/all` (filtrlar: o‘qituvchi, daraja, holat, kurs, sana, qidiruv), `GET /admin/stats`, `PATCH /{id}` bilan block/unblock |
| Video dars | `/groups/{id}/video-rooms*` va `/video-rooms/*` — [`group-video-lessons.md`](group-video-lessons.md) |

Baholash uchun alohida endpoint yo‘q: mavjud `/teacher/{writing,speaking,homework}/{id}/grade` ishlatiladi.

## 7. Bildirishnomalar (sayt ichida; e-mail va Telegram yo‘q)

- Talaba guruhga qo‘shildi → o‘qituvchiga.
- Yangi e’lon → talabalarga.
- Yangi vazifa yoki muddat o‘zgarishi → talabalarga.
- Chatda yangi xabar → a’zolarga. Har bir guruhga bitta o‘qilmagan bildirishnoma beriladi, har bir xabar uchun alohida emas.
- Talaba ish topshirdi → guruh o‘qituvchisiga.
- Ish tekshirildi va fikr yozildi → talabaga. Bu bildirishnoma guruhdan tashqari barcha Schreiben/Sprechen/Hausaufgabe baholashlariga ham ishlaydi.

Bildirishnoma yaratishdagi xato topshirish yoki baholashni hech qachon bekor qilmaydi.

## 8. Frontend

- **Talaba:**
  - sidebar'da „Guruhlar“ bo‘limi;
  - `/groups` — guruh kartochkalari (o‘qilmagan xabarlar, oxirgi xabar, vazifalar holati); qo‘shilish faqat taklif havolasi orqali;
  - `/group-invite/[token]` — guruh, o‘qituvchi va „Guruhga qo‘shilish“ tugmasi;
  - `/groups/[id]` — Umumiy, Video dars, Chat, E’lonlar, Vazifalar, Mening natijalarim, A’zolar.
- **O‘qituvchi:**
  - teacher navigatsiyasida „Guruhlar“;
  - `/teacher/groups` — ro‘yxat, filtrlar, guruh yaratish, taklif havolasi (nusxalash, Telegram, WhatsApp), o‘chirish;
  - `/teacher/groups/[id]` — Umumiy (dashboard), Video darsni boshqarish, Chat, E’lonlar, Vazifalar (dars + muddat, talabalar kesimidagi jadval), O‘quvchilar (filtr va saralash), Sozlamalar (tahrir, taklif havolasi, chat rejimi, a’zolar, o‘chirish), Audit;
  - `/teacher/groups/[id]/students/[sid]` — darslar, vazifalar, topshiriqlar (matn, audio, baholash), yo‘nalishlar, faollik.
- **Admin:** `/admin/groups` — statistika, filtrlar, bloklash/arxivlash/o‘chirish. Video darslar monitoringi: `/admin/video-rooms`.

## 9. Testlar (lokal, 2026-11-21)

- **`tests/test_study_groups.py` — 12 test OK.** Tekshiriladi:
  - API kontrakti: hamma route login talab qiladi, so‘rov tanasida user/role yuborib bo‘lmaydi;
  - kod formati va hash saqlanishi;
  - rollar: student guruh yarata olmaydi, teacher boshqa teacher tayinlay olmaydi, begona guruhni boshqara olmaydi;
  - kodlar: noto‘g‘ri, muddati o‘tgan, to‘xtatilgan, bekor qilingan, limiti tugagan, sig‘im to‘lgan, o‘z guruhi, chiqarilgan talaba, rate limit;
  - chat: begona 404, teacher-only rejim, yozish huquqi olingan talaba, moderatsiya, o‘qilmaganlar;
  - e’lonlar va bildirishnomalar;
  - LMS ma’lumotidan hisoblangan dashboard va jadval;
  - guruh orqali baholash; talaba guruhdan chiqqach ruxsat yo‘qoladi;
  - blocked/archived holatlar; admin ro‘yxati va statistika.
- **Butun backend:** 810 test OK (17 skipped). Mavjud baholash servislari regressiyasiz ishlaydi.
- **HTTP end-to-end:** lokal uvicorn, haqiqiy login, 38 ta tekshiruv, hammasi PASS.
- **Frontend:** `tsc` OK, `eslint` OK, `next build` OK.
- **Migratsiya:** test bazada upgrade → downgrade → upgrade o‘tdi.

## 10. Qolgan ishlar va cheklovlar

- **Chat polling bilan ishlaydi** (5 s). Fayl va rasm yuborish keyingi bosqichga qoldirildi.
- **Guruhda bitta o‘qituvchi bor.** Ikkinchi (yordamchi) o‘qituvchi tushunchasi yo‘q. Ruxsatlar SUPER_ADMIN tomonidan rol orqali beriladi.
- **Mavjud „Meine Schüler“ va Schreiben/Sprechen navbatlari** hamon faqat `TeacherAssignment` kurslarini ko‘rsatadi. Guruh talabalari ishlari guruh sahifasida ko‘rinadi.
- **Deadline'lar:** LMS'ning o‘zida deadline yo‘q, shuning uchun muddat guruh vazifasi (`study_group_tasks.due_at`) va `writings.closes_at` dan olinadi.
- Video darslarning holati va cheklovlari: [`group-video-lessons.md`](group-video-lessons.md).
