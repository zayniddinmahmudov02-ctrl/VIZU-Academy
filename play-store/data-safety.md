# Play Console → App content → Data safety (draft, from the code 2026-12-24)

Answer the form with this table. "Collected" = leaves the device to our server. Everything is encrypted in transit (HTTPS). Users can ask for deletion:
https://vizu-deutsch.com/delete-account (also in the app: Settings → "Akkauntni o'chirish"). We do not sell data, have no ads and no third-party analytics SDKs.
Check each row against Google's current definitions in the console before submitting (the form changes).

| Data type (Play category) | Collected | Shared | Required? | Why |
|---|---|---|---|---|
| Name (Personal info) | yes | no | required | account, teacher sees names |
| Email address | yes | no | optional (login by phone number is also possible) | account, login |
| Phone number | yes | no | optional (login id / optional verification via Telegram bot) | account, abuse protection |
| User IDs (username, Telegram id when logging in through Telegram) | yes | no | required | account |
| Other personal info (country, interface language) | yes | no | optional | profile |
| Photos (profile photo) | yes | no | optional | profile |
| Voice or sound recordings (speaking tasks, VIZU-Teacher / Dialog voice) | yes | see note | optional (only when the user records) | speaking practice and AI feedback |
| Other user-generated content (written answers, chat and group messages) | yes | see note | optional | learning, grading, chat |
| App interactions (progress, test results, learning time, activity) | yes | no | required | learning progress |
| Purchase history (orders made on the website, stored on the account) | yes | no | n/a in the Play build (no purchase UI) | accounting |
| Device or other IDs (IP address and device / browser type in login history, session tokens) | yes | no | required | security, fraud protection |

Note on sharing: texts and voice recordings may be sent to AI service providers (currently Google Gemini and Groq) to produce feedback and speech
recognition. Google treats processing by a service provider on our behalf as NOT "sharing"; the owner confirms this wording in the console. Telegram receives
the contact the user sends to the verification bot (optional feature, not part of the app data).

Not collected: precise or approximate location, contacts, calendar, files and documents, health or financial account data, crash logs / diagnostics (none sent), advertising ID.

Security practices section: data encrypted in transit = yes; users can request deletion = yes (URL above); independent security review = no.

Retention (also in /privacy and /delete-account): deletion requests are processed within 30 days (OWNER DECISION: change the number on both pages if you want
another period); accounting records of payments and orders and the administrators' security log stay as long as the law and fraud protection need.
