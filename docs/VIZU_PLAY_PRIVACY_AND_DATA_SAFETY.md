# VIZU – privacy, account deletion and Data safety (Play draft)

Status 2026-12-10. **Draft for the owner; no legal text was invented.** Items in [brackets] are owner input (company / legal
data, retention periods). Google's rules (account deletion page 13327111, Data safety form) must be re-read on submission day.
Nothing here is live: the website has **no privacy-policy page, no terms page and no account-deletion function today** (audit G1, G2).

## 1. Required URLs and contact (all blockers until they exist)

| Item | State | Needed |
|---|---|---|
| Privacy policy URL (public, no login, same language as the listing) | **missing** | page e.g. `https://vizu-deutsch.com/privacy` (uz + de + en + ru like the rest of the site), linked in the app (login / settings) and in the Play listing |
| Terms of service URL | **missing** | `https://vizu-deutsch.com/terms` (the VC terms are an open item of `VIZU_COIN_COMPLIANCE_READINESS.md` #7) |
| Account-deletion web URL | **missing** | `https://vizu-deutsch.com/delete-account` (reachable without the app, names "VIZU Academy" / the app) |
| Contact | [legal entity or person name, postal address, support e-mail, phone — owner] | shown in policy and Play Console |
| Support website | `https://vizu-deutsch.com` (exists) | |

## 2. Personal data the platform holds (from `models/user.py` and module docs)

Account: e-mail, username, login phone, phone number, first / last name, country, profile image, preferred language, Telegram id
(if linked), password hash, role, ban / suspension state, premium dates, last login. Learning: attempts, results, progress,
certificates, medals, groups / classroom membership, homework / writing / speaking submissions (speaking = audio files for teacher
grading — **confirm retention**), VIZU Dialog text, scores and phoneme labels (**no raw audio stored**, `VIZU_DIALOG.md`), AI
Teacher and "Ustozga savol" messages, Global Chat messages, support tickets. Money: orders, receipts / payment references,
VC ledger (immutable, plain user ids), audit logs.
Device data: IP in audit / security logs; no advertising id, no analytics SDK found in the Android shell (Capacitor + 3 official
plugins only). Login session in Keystore-encrypted storage on the device.

Third-party AI / speech processing (configured server-side; owner to confirm the **active** list before writing the policy):
Google Gemini, Groq (text / tutor), Azure speech (optional), offline Vosk speech recognition (overlay 92, no external service).
Disclose which user text / audio is sent to which provider and that audio for Dialog is processed transiently.

## 3. Permissions and runtime disclosures (Android)

| Permission | Why (user-visible reason) | When asked |
|---|---|---|
| `RECORD_AUDIO`, `MODIFY_AUDIO_SETTINGS` | Speaking practice (Sprechen) and VIZU Dialog: the student's voice is recorded to be assessed / checked | at the first recording, runtime prompt |
| `CAMERA` | "Take photo" in the profile-photo / upload picker | only when the student picks camera |
| `POST_NOTIFICATIONS`, `FOREGROUND_SERVICE`, `FOREGROUND_SERVICE_MEDIA_PLAYBACK` | media notification with lock-screen controls while music plays | media notification; no push is built (`mobile-notifications.md`) |
| `INTERNET`, `ACCESS_NETWORK_STATE` | the site and offline banner | install |
| (not requested) storage, location, contacts, `REQUEST_INSTALL_PACKAGES`, advertising id | — | — |

Suggested in-app disclosure before the first microphone use (text for the owner to approve, uz + de): "VIZU records your voice
only while you press record, to check your pronunciation / for your teacher's assessment. [Retention: …]". Notifications: no
permission is requested for push because push is not built; ask "at the right moment" only when it is.

## 4. Account deletion (blocker, design proposal – not built)

Play requires, for any app that lets users create an account: an in-app path to request deletion **and** a public web URL,
disclosed in the Data safety form; data tied to the account must be deleted, retention only for stated legitimate reasons
(security, fraud prevention, regulatory / accounting) disclosed in the privacy policy.

Proposal (needs owner decisions on retention):

1. `POST /users/me/deletion-request` (auth, password re-entry) → marks the account `deletion_requested_at`, logs out, and a
   staff / scheduled script (`plan` / `apply --confirm` pattern, backup first, audit entry) executes it; the public page
   `/delete-account` explains the process and offers a form / e-mail for people who cannot log in.
2. Execution = **anonymise**: remove name, e-mail, phone, Telegram id, photo, username (replace by a random handle), chat and
   support messages, speaking / writing files, AI messages; revoke tokens; set inactive. Keep, without personal fields:
   orders and VC ledger rows (accounting; ledger is immutable by design), audit rows. State this in the policy.
3. In-app entry: Settings → "Konto löschen / Hisobni o'chirish" (inside the Android app and the website).
4. Tests: RBAC (a student can only request their own deletion), IDOR, idempotence, a test DB only. **No production account is
   deleted while testing.**

## 5. Data safety form – draft answers (verify each against the final code and policy)

| Data type | Collected | Shared | Purpose | Optional | Encrypted in transit | Deletable |
|---|---|---|---|---|---|---|
| Name, e-mail, phone, user id | yes | no (processors only: hosting) | account, app functionality | no | yes (HTTPS) | yes, after account deletion is built |
| Photos (profile image) | yes | no | account | yes | yes | yes |
| Audio files (speaking submissions; Dialog processed transiently) | yes | with AI / speech processors where used — confirm | app functionality | yes (feature) | yes | yes |
| Messages (chat, support, AI Teacher, Ustozga savol) | yes | AI text to providers — confirm | app functionality | yes | yes | yes |
| App activity (progress, results) | yes | no | app functionality, analytics inside the app | no | yes | yes |
| Purchase history (orders, VC) | yes | no | account, accounting | no | yes | partly (retained, anonymised) |
| Device / other ids, location, contacts, ads | no | — | — | — | — | — |

"Data is encrypted in transit": yes. "Users can request deletion": answer yes **only after** section 4 is live. No data is sold.
Children: the audience and any minimum age must be decided by the owner (Families policy applies if children are targeted).

## 6. Release gate

The app must not be submitted until: privacy page + terms page + deletion URL + in-app deletion entry exist and are public, the
Data safety form matches this table, and the microphone / retention wording is approved. These are website changes (additive)
and need owner approval to build and deploy.
