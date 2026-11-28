# GitHub main → production avtomatik deploy (2026-11-28)

`main`ga push → GitHub Actions testlar (backend unittest, frontend `tsc` + unit) → serverda xavfsiz deploy. Fayllar:

| Fayl | Vazifasi |
| --- | --- |
| `.github/workflows/deploy-production.yml` | push / qo'lda ishga tushirish; `checks` → `deploy` (environment `production`) |
| `scripts/deploy/server-deploy.sh` | serverdagi deploy: `--check` (faqat o'qish) yoki `--deploy` |
| `scripts/deploy/vizu-deploy-gate.sh` | serverda `/usr/local/bin/vizu-deploy-gate` — GitHub kaliti faqat `check <sha>` / `deploy <sha>` ishlata oladi |

## Xavfsizlik qoidalari (skriptda)

- Har bir fayl uchta holat bilan solishtiriladi: serverdagi joriy fayl, `HEAD`, push qilingan commit. Server fayli commitdagidan **boshqa** va
  `HEAD`dagidan ham boshqa bo'lsa (commit qilinmagan o'zgarish) — **hech narsaga tegmasdan TO'XTAYDI** (exit 3, fayllar ro'yxati bilan).
  Ko'r-ko'rona `reset` yo'q; commitda bo'lmagan untracked fayllarga (loglar, yuklamalar, tasodifiy fayllar) tegilmaydi.
- Avval zaxira: `pg_dump` + scratch bazaga tiklash tekshiruvi (jonli yozuvlarni hisobga oladi), Hören / Modelltest audio tar, SHA256SUMS,
  almashtiriladigan fayllar nusxasi (`/var/backups/vizu/pre-deploy-<sha>-…`). Zaxira bo'lmasa deploy yo'q.
- Migratsiya: bitta head; SQL preview'da `DROP TABLE/COLUMN/INDEX/CONSTRAINT`, `DELETE`, `TRUNCATE` bo'lsa — fayllar qaytariladi, deploy to'xtaydi
  (bunday migratsiya faqat qo'lda, ko'rib chiqilgan deploy bilan). Avtomatik downgrade hech qachon yo'q.
- Backend restart + health; frontend faqat `frontend/scripts/deploy-frontend.sh` orqali (A/B slot: yangi slot sog'lom bo'lmaguncha eskisi ishlaydi).
- Smoke: health 200, himoyalangan API anonim 401, sahifalar 200, servislar active. Telegram botlar (`nano_bot`, `telegram-cours2026`)ga tegilmaydi,
  faqat active ekani tekshiriladi.
- GitHub kaliti serverda `command="/usr/local/bin/vizu-deploy-gate",no-pty,…` bilan cheklangan: boshqa buyruq, shell, port forwarding — rad.
  Faqat `origin/main`dagi commit qabul qilinadi; deploy skripti shu commitning o'zidan olinadi.

## Egasi bir marta qiladigan ishlar

1. **Joriy lokal daraxtni push qiling** (GitHub Desktop): ichida `scripts/deploy/`, `.github/workflows/` bo'lsin. 2026-11-28 tekshiruvi: serverdagi
   525 ta "dirty" yozuvdan 522 tasi lokal daraxt bilan bayt-ma-bayt bir xil (overlay'lar), 2 tasi serverdagi eski tasodifiy fayl
   (`package-lock.json` — bo'sh, 2026-10-02; `hlarni xavfsiz saqlash` — terminal chiqishi, 2026-10-13; tegilmadi, o'chirish egasining qarori),
   GitHub `main` (`b079aac2`) esa 20 faylda serverdan eskiroq edi — shuning uchun push qilinmaguncha deploy to'xtaydi (to'g'ri xatti-harakat).
2. **GitHub → Settings → Secrets and variables → Actions** — uchta secret (qiymatlar repoda yo'q):
   - `PROD_SSH_KEY` — `D:\vz_keys\github_actions_deploy\id_ed25519` faylining **butun matni** (shaxsiy kalit, faqat shu yerga);
   - `PROD_SSH_HOST` — server manzili;
   - `PROD_SSH_KNOWN_HOSTS` — `D:\vz_keys\github_actions_deploy\known_hosts_line.txt` dagi bitta qator (server host kaliti, ochiq ma'lumot).
3. Ixtiyoriy: **Settings → Environments → production → Required reviewers** — har deploydan oldin qo'lda tasdiq.
4. Birinchi deployni **Actions → Deploy production → Run workflow** bilan kuzating. Natija serverda: `/var/backups/vizu/pre-deploy-*/deploy-result.txt`.

## Qo'lda tekshirish (serverda, root)

```
cd /opt/vizu/VIZU-Academy && git fetch origin main
bash scripts/deploy/server-deploy.sh --check $(git rev-parse origin/main)   # hech narsa o'zgarmaydi
```

Exit kodlari: 3 — commit qilinmagan server o'zgarishi; 4 — boshqa deploy ishlayapti; 5 — zaxira tekshiruvi o'tmadi; 6 — head / destruktiv
migratsiya; 7 — backend import bo'lmadi; 8 — backend health; 9 — frontend (eski slot ishlashda davom etadi); 10 — smoke.

## Orqaga qaytarish

Kod: `git reset --mixed <previous-head.txt> && git checkout <previous> -- $(cat updated-paths.txt) && systemctl restart vizu-backend`
(fayllar zaxira papkasida). Frontend: `docs/deploy-frontend.md` (oldingi slot). Baza: faqat zaxiradan, qo'lda, ko'rib chiqib — avtomatik downgrade yo'q.

## Kalitni bekor qilish

Serverda `/root/.ssh/authorized_keys` dagi `github-actions-vizu-deploy` qatorini o'chirish (oldingi nusxa:
`/var/backups/vizu/pre-deploy-gate-20261128-152156/authorized_keys.before`) va GitHub'dagi `PROD_SSH_KEY` secretni o'chirish.
