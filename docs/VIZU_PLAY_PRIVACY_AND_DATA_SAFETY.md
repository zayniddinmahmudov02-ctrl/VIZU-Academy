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
grading — **confirm retention**), VIZU-Teacher voice chat (**no raw audio stored**, usage minutes only), AI
Teacher and "Ustozga savol" messages, Global Chat messages, support tickets. Money: orders, receipts / payment references,
VC ledger (immutable, plain user ids), audit logs.
Device data: IP in audit / security logs; no advertising id, no analytics SDK found in the Android shell (Capacitor + 3 official
plugins only). Login session in Keystore-encrypted storage on the device.

Third-party AI / speech processing (configured server-side; owner to confirm the **active** list before writing the policy):
Google Gemini, Groq (text / tutor), Azure speech (optional), offline Vosk speech recognition (overlay 92, no external service).
Disclose which user text / audio is sent to which provider and that audio for the voice chat is processed transiently.

## 3. Permissions and runtime disclosures (Android)

| Permission | Why (user-visible reason) | When asked |
|---|---|---|
| `RECORD_AUDIO`, `MODIFY_AUDIO_SETTINGS` | Speaking practice (Sprechen) and VIZU-Teacher voice chat: the student's voice is recorded to be assessed / checked | at the first recording, runtime prompt |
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
| Audio files (speaking submissions; voice chat processed transiently) | yes | with AI / speech processors where used — confirm | app functionality | yes (feature) | yes | yes |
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
## 7. Phone number and verification – privacy policy draft text (owner and counsel to review; not a statement of legal compliance)

Phone verification is mandatory for every account (`VIZU_PHONE_VERIFICATION.md`). Draft wording for the privacy page (uz / de / en versions to follow after approval):

- **Why we collect your phone number.** To confirm that every account belongs to a real person who can be reached, to protect accounts against
  misuse and duplicate or fake registrations, to recover access, and to contact you about your course or payments when needed.
- **How verification works.** You enter your number and choose SMS or Telegram. By SMS we send a one-time 6-digit code that is valid for a few
  minutes and can be tried only a few times. By Telegram you open our verification bot and share your own contact with the button Telegram
  provides; we compare the shared number with the one you entered. A number can be verified for one account only.
- **Who processes it.** Our SMS provider (named in the final policy once chosen) receives your number and the code message; Telegram processes
  the contact you share with the bot. Hosting providers process data on our behalf. We do not sell phone numbers and do not use them for advertising.
- **What we store.** The number, the time and method of verification, and technical records of each attempt (time, channel, result, a hashed
  network address, masked number). One-time codes are never stored in readable form: only a keyed hash, which is useless after expiry. Staff see
  masked numbers; a manual confirmation by an administrator needs a written reason and is recorded permanently.
- **Protection.** Transport encryption (HTTPS), limits on attempts and requests, keyed hashing of codes, access restricted by role, audit log.
- **Your choices and requests.** You can change your number in your profile (it must be verified again). To ask for access, correction or deletion
  of your data, including the phone number, write to the support contact in section 1; deletion of the number means the account can no longer be used
  because verification is mandatory, so deletion is handled together with account deletion (section 4, not built yet).
- **Retention** (implemented 2026-12-11 as the default, owner may change `PHONE_VERIFICATION_RETENTION_DAYS`): code / token hashes cleared 24 h after an attempt ends,
  attempt records deleted after 12 months, the verified number as long as the account exists, manual-confirmation records kept without the full number. Public page: `/privacy`.

Data safety form: "Phone number" is collected (required, account management, security / fraud prevention), not shared with third parties except the
processors named above, encrypted in transit. Update section 5 when the provider is chosen.
