# Play Console → App content → App access

The app needs a login for almost everything, so Google reviewers need a way in. The project rule is: **no test users, forged tokens or test payments are
created on production by Claude**. So the owner creates the reviewer account:

1. Register one normal account on https://vizu-deutsch.com with a mailbox you control (use a name like "Google Play Review"; no real student data).
2. Optional but recommended: in the admin panel give that account access to the A1 course (a normal admin action), because the Google Play build is
   consumption only — a reviewer without access would only see the free first lessons and could think the app is empty.
3. In Play Console → App access choose "All or some functionality is restricted", add the instructions below, and type the account's e-mail and password
   into the console's own fields (the password is never written into this repository).

Instructions for the reviewer (paste into the console):

> Open the app, tap "Kirish" (Login) and sign in with the credentials above. After login you see the dashboard. Open "A1–C1 Kurse" for the course map
> "Mein Weg nach Deutschland" and open any lesson (video, vocabulary, grammar, reading, listening, writing, speaking). "Vorbereitung" has the exam
> practice, "Spiele" the games, "Woerterbuch" the dictionary. The account can be deleted in Settings → "Akkauntni o'chirish". No special hardware,
> location or one-time codes are needed (phone verification is optional and can be skipped).

Do not create a second account for the same purpose without telling support; delete the reviewer account after the review (Settings → delete, then run
`app/scripts/account_deletion.py`).
