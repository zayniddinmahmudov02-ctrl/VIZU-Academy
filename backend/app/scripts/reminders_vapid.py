"""Creates the VAPID key pair of the study reminders and appends it to the backend .env.

    python -m app.scripts.reminders_vapid [--env-file .env]            # only reports
    python -m app.scripts.reminders_vapid [--env-file .env] --apply    # writes the keys

Writes once: an existing VAPID_PRIVATE_KEY is kept (a new key would cut off every subscribed browser). The private key is written to
the file only and never printed."""

import argparse
from pathlib import Path

from app.services.reminders.webpush import generate_vapid_keys


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--env-file", default=".env")
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    path = Path(args.env_file)
    content = path.read_text(encoding="utf-8") if path.exists() else ""
    if any(line.startswith("VAPID_PRIVATE_KEY=") and line.split("=", 1)[1].strip() for line in content.splitlines()):
        print("VAPID keys already present: nothing changed.")
        return 0
    if not args.apply:
        print(f"No VAPID keys in {path}. Run again with --apply to create them.")
        return 0
    public, private = generate_vapid_keys()
    lines = [line for line in content.splitlines() if not line.startswith(("VAPID_PUBLIC_KEY=", "VAPID_PRIVATE_KEY="))]
    lines += [f"VAPID_PUBLIC_KEY={public}", f"VAPID_PRIVATE_KEY={private}"]
    with path.open("w", encoding="utf-8", newline="\n") as handle:  # an existing file keeps its permissions
        handle.write("\n".join(lines) + "\n")
    print(f"VAPID keys written to {path}. Public key: {public}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
