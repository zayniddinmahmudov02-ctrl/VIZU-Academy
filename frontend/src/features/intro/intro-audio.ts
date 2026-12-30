// Server only: the "Ovozni yoqish" button exists when the owner has put public/assets/audio/pingvin.mp3 into the
// project (checked when the home page is built). Without the file there is no button and no failing request.

import { existsSync } from "node:fs";
import path from "node:path";

export function introAudioSrc(): string | undefined {
  return existsSync(path.join(process.cwd(), "public", "assets", "audio", "pingvin.mp3")) ? "/assets/audio/pingvin.mp3" : undefined;
}
