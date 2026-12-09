"""VIZU Dialog without a database: the five written A1 dialogues (German + Uzbek integrity), answer templates, the pronunciation layer, the decisions, the audio checks and the
provider adapters (every network call is mocked: no test uses a real or paid service)."""

import base64
import json
import re
import unittest
from unittest import mock

from fastapi import HTTPException

from app.services.dialog import answers, audio, config, evaluate, providers, settings_store, tts
from app.services.dialog import pronunciation as pron
from app.services.dialog.content import TOPICS

TH = {"accept_accuracy": 75, "min_pronunciation": 60, "min_confidence": 30, "max_retries": 3}


def wav(seconds: float = 1.0, rate: int = 16000) -> bytes:
    return audio.pcm_to_wav(b"\x01\x02" * int(rate * seconds), rate)


class T:  # a stand-in for DialogTurn
    def __init__(self, **kw):
        self.accepted, self.intent, self.slot, self.hint_de, self.hint_uz, self.text_de = [], "X", None, "", "", "Ich heiße Anna."
        self.__dict__.update(kw)


class TestShippedDialogues(unittest.TestCase):
    def test_five_published_a1_topics_with_complete_scripts(self):
        self.assertEqual([t["slug"] for t in TOPICS], ["sich-vorstellen", "im-cafe", "im-supermarkt", "unterwegs-in-der-stadt", "mein-tagesablauf"])
        self.assertEqual({t["scene_key"] for t in TOPICS}, set(config.SCENES))
        for t in TOPICS:
            with self.subTest(topic=t["slug"]):
                self.assertEqual(t["level"], "A1")
                self.assertGreaterEqual(len(t["turns"]), 12)
                self.assertLessEqual(len(t["turns"]), 24)
                self.assertEqual(t["turns"][0]["speaker"], "bot", "a dialogue starts with the bot")
                self.assertEqual(t["turns"][-1]["speaker"], "bot", "a dialogue ends with the bot's farewell")
                self.assertGreaterEqual(sum(1 for x in t["turns"] if x["kind"] == "answer"), 3, "enough personalised answer slots")
                self.assertGreaterEqual(sum(1 for x in t["turns"] if x["kind"] == "repeat"), 3, "enough pronunciation turns")
                self.assertTrue(t["title_de"] and t["title_uz"] and t["description_de"] and t["description_uz"])

    def test_every_turn_has_german_uzbek_state_and_expected_answer(self):
        for t in TOPICS:
            last = len(t["turns"])
            for x in t["turns"]:
                where = f"{t['slug']}#{x['position']}"
                with self.subTest(turn=where):
                    self.assertTrue(x["text_de"].strip() and x["text_uz"].strip())
                    self.assertEqual(x["next_position"], x["position"] + 1 if x["position"] < last else None)
                    self.assertFalse(re.search(r"[Ѐ-ӿ]", x["text_uz"]), "Uzbek is written in Latin letters")
                    self.assertFalse(re.search(r"[a-z]'[a-z]", x["text_uz"]), "use ʻ / ʼ, not an ASCII apostrophe")
                    self.assertEqual(x["text_de"].count("{"), x["text_de"].count("}"))
                    if x["speaker"] == "bot":
                        self.assertEqual(x["kind"], "say")
                    if x["kind"] == "repeat":
                        self.assertTrue(x["hint_de"] and x["hint_uz"])
                        self.assertTrue(x["vocab"], "a pronunciation turn teaches words")
                        self.assertTrue(x["text_de"].rstrip().endswith((".", "!", "?")), "a target sentence is a full sentence")
                    if x["kind"] == "answer":
                        self.assertTrue(x["accepted"] and x["intent"] and x["hint_de"] and x["hint_uz"])
                        self.assertIsNotNone(answers.match(x["text_de"], x["accepted"]), "the model answer is accepted by its own templates")
                        for template in x["accepted"]:
                            answers.compile_template(template)

    def test_slots_used_by_the_bot_are_captured_earlier(self):
        for t in TOPICS:
            captured = set()
            for x in t["turns"]:
                for name in re.findall(r"\{([a-z_]+)(?:\|[^}]*)?\}", x["text_de"] if x["speaker"] == "bot" else ""):
                    self.assertIn(name, captured, f"{t['slug']}#{x['position']} speaks {{{name}}} before the student gave it")
                    self.assertIn("|", x["text_de"], "a slot in a bot line has a fallback")
                if x.get("slot"):
                    captured.add(x["slot"])

    def test_personalised_intro_answers_are_understood_in_several_wordings(self):
        intro = TOPICS[0]["turns"]
        name = next(x for x in intro if x.get("intent") == "NAME")["accepted"]
        for said, expected in (("Ich heiße Anna.", "Anna"), ("ich heisse jasur", "Jasur"), ("Mein Name ist Dilnoza Karimova", "Dilnoza Karimova"), ("Hallo, ich bin Timur", "Timur"), ("Aziz", "Aziz")):
            self.assertEqual(answers.match(said, name), {"name": expected}, said)
        self.assertIsNone(answers.match("Ich möchte einen Kaffee", name))
        country = next(x for x in intro if x.get("intent") == "COUNTRY")["accepted"]
        self.assertEqual(answers.match("Ich komme aus Usbekistan", country), {"country": "Usbekistan"})
        self.assertEqual(answers.match("Ich bin aus Kasachstan.", country), {"country": "Kasachstan"})
        city = next(x for x in intro if x.get("intent") == "CITY")["accepted"]
        self.assertEqual(answers.match("Ich wohne in Taschkent", city), {"city": "Taschkent"})

    def test_a_wrong_direction_is_not_accepted_in_the_city_dialogue(self):
        city = TOPICS[3]["turns"]
        direction = next(x for x in city if x.get("intent") == "DIRECTION")["accepted"]
        self.assertIsNotNone(answers.match("Ich gehe zuerst geradeaus bis zur Ampel", direction))
        self.assertIsNotNone(answers.match("geradeaus", direction))
        self.assertIsNone(answers.match("Ich gehe zuerst links", direction))
        self.assertIsNone(answers.match("Ich gehe nach rechts", direction))


class TestAnswers(unittest.TestCase):
    def test_render_fills_slots_and_fallbacks(self):
        self.assertEqual(answers.render("Schön, {name|mein Freund}!", {"name": "Anna"}), "Schön, Anna!")
        self.assertEqual(answers.render("Schön, {name|mein Freund}!", {}), "Schön, mein Freund!")
        self.assertEqual(answers.render("Hallo{name|}!", {}), "Hallo!")
        self.assertEqual(answers.render("Hallo, {name|}!", {}), "Hallo!")

    def test_clean_slot_limits_and_titlecases_names(self):
        self.assertEqual(answers.clean_slot("name", "  anna  "), "Anna")
        self.assertEqual(len(answers.clean_slot("name", "x" * 200)), 40)
        self.assertEqual(answers.clean_slot("age", "zwanzig"), "zwanzig")

    def test_free_answer_needs_a_real_phrase(self):
        self.assertTrue(answers.is_free_answer("Ich spiele Fußball"))
        self.assertFalse(answers.is_free_answer("äh"))
        self.assertFalse(answers.is_free_answer("123 456"))


class TestPronunciation(unittest.TestCase):
    def test_exact_and_spelling_variants_are_accepted(self):
        self.assertEqual(pron.compare("Ich heiße Anna", "ich heisse anna").word_accuracy, 100)
        self.assertEqual(pron.compare("Ich bin 20 Jahre alt", "Ich bin zwanzig Jahre alt").word_accuracy, 100)
        self.assertEqual(pron.compare("um 6 Uhr", "Um sechs Uhr").word_accuracy, 100)
        self.assertEqual(pron.compare("ich bin 21 Jahre alt", "Ich bin einundzwanzig Jahre alt").word_accuracy, 100)

    def test_missing_wrong_extra_words_and_order(self):
        comp = pron.compare("Ich komme aus", "Ich komme aus Usbekistan")
        self.assertEqual((comp.missing, comp.completeness), (["usbekistan"], 75))
        wrong = pron.compare("Ich bin aus Usbekistan", "Ich komme aus Usbekistan")
        self.assertEqual(wrong.wrong, [("komme", "bin")])
        self.assertFalse(pron.compare("aus ich komme", "Ich komme aus").order_ok)
        self.assertTrue(pron.compare("Ich komme aus", "Ich komme aus").order_ok)
        self.assertEqual(pron.compare("", "Ich komme aus").word_accuracy, 0)

    def test_typical_german_sound_problems_are_named_as_hints(self):
        codes = lambda heard, expected: {i["code"] for i in pron.compare(heard, expected).issues}  # noqa: E731
        self.assertIn("ch", codes("ik bin müde", "ich bin müde"))
        self.assertIn("ue", codes("ich bin mude", "ich bin müde"))
        self.assertIn("oe", codes("ich mochte kaffee", "ich möchte kaffee"))
        self.assertIn("ending", codes("ich habe eine tasch", "ich habe eine tasche"))
        for issue in pron.compare("ik bin mude", "ich bin müde").issues:
            self.assertEqual(issue["source"], "text_comparison", "a text-based hint never claims to be a phoneme measurement")

    def test_recognition_confidence_is_never_reported_as_pronunciation(self):
        plain = pron.assess("Ich heiße Anna", "Ich heiße Anna")
        self.assertIsNone(plain.pronunciation_score)
        self.assertEqual((plain.basis, plain.phoneme_level, plain.provider), ("recognition_match", False, "none"))
        typed = pron.assess("Ich heiße Anna", "Ich heiße Anna", typed=True)
        self.assertEqual((typed.basis, typed.provider), ("text_only", "text"))

    def test_provider_scores_and_phonemes_are_used_only_when_present(self):
        provider = pron.ProviderPron("azure", 82, 77, 100, 70, True, [{"word": "Ich", "accuracy": 90, "phonemes": [{"phoneme": "ç", "accuracy": 40}]}])
        got = pron.assess("Ich heiße Anna", "Ich heiße Anna", provider)
        self.assertEqual((got.basis, got.pronunciation_score, got.phoneme_level, got.fluency, got.prosody), ("provider", 82, True, 77, 70))
        self.assertTrue(any(i["code"] == "phoneme" for i in got.issues))
        weak_rhythm = pron.assess("Ich heiße Anna", "Ich heiße Anna", pron.ProviderPron("azure", 80, 70, 100, 40, False, []))
        self.assertTrue(any(i["code"] == "stress" for i in weak_rhythm.issues))
        self.assertFalse(any(i["code"] == "stress" for i in pron.assess("Ich heiße Anna", "Ich heiße Anna").issues), "no stress claim without audio analysis")


class TestDecisions(unittest.TestCase):
    TARGET = ["Ich komme aus Usbekistan."]

    def rep(self, heard, conf=0.9, provider=None, obs=None, th=TH):
        return evaluate.judge_repeat(heard, conf, self.TARGET, provider, obs, th)[0]

    def test_repeat_outcomes(self):
        self.assertEqual(self.rep("Ich komme aus Usbekistan").outcome, config.ACCEPT)
        self.assertEqual(self.rep("ich komme aus usbekistan.").outcome, config.ACCEPT)
        self.assertEqual(self.rep("").outcome, config.RETRY_AUDIO)
        self.assertEqual(self.rep("Ich komme aus Usbekistan", conf=0.1).outcome, config.RETRY_AUDIO)
        self.assertEqual(self.rep("Ich komme aus Usbekistan", obs={"intelligibility": "niedrig"}).outcome, config.ACCEPT, "good words win over a vague remark")
        self.assertEqual(self.rep("Ich komme Usbekistan").outcome, config.RETRY_PRONUNCIATION)
        self.assertEqual(self.rep("Das Wetter ist schön").outcome, config.RETRY_ANSWER)
        self.assertEqual(self.rep("aus Usbekistan komme ich").outcome, config.RETRY_ANSWER, "another word order")

    def test_weak_provider_pronunciation_retries_even_when_the_words_are_right(self):
        weak = pron.ProviderPron("azure", 45, 60, 100, 60, True, [])
        self.assertEqual(self.rep("Ich komme aus Usbekistan", provider=weak).outcome, config.RETRY_PRONUNCIATION)
        self.assertEqual(self.rep("Ich komme aus Usbekistan", provider=pron.ProviderPron("azure", 88, 80, 100, 80, True, [])).outcome, config.ACCEPT)
        self.assertEqual(self.rep("Ich komme aus Usbekistan", provider=weak, th={**TH, "min_pronunciation": 40}).outcome, config.ACCEPT, "the threshold is configurable")

    def test_the_accept_threshold_is_configurable(self):
        self.assertEqual(self.rep("Ich komm aus Usbekistan").outcome, config.ACCEPT, "a slightly different word form is close enough")
        self.assertEqual(self.rep("Ich komm aus Usbekistan", th={**TH, "accept_accuracy": 100}).outcome, config.RETRY_PRONUNCIATION)
        self.assertEqual(self.rep("Ich komme aus", th={**TH, "accept_accuracy": 40}).outcome, config.RETRY_PRONUNCIATION, "a missing word in a short sentence is never accepted")

    def test_answer_outcomes(self):
        turn = T(accepted=["Ich komme aus {country}", "{country}"], intent="COUNTRY", slot="country")
        with mock.patch.object(evaluate.tutor, "available", return_value=False):
            good, _ = evaluate.judge_answer("Ich komme aus Usbekistan", 0.9, turn, "Woher kommst du?", None, None, TH)
            self.assertEqual((good.outcome, good.slots), (config.ACCEPT, {"country": "Usbekistan"}))
            bad, _ = evaluate.judge_answer("Ich möchte einen Kaffee und Kuchen", 0.9, turn, "Woher kommst du?", None, None, TH)
            self.assertEqual(bad.outcome, config.RETRY_ANSWER)
            nothing, _ = evaluate.judge_answer("", None, turn, "Woher kommst du?", None, None, TH)
            self.assertEqual(nothing.outcome, config.RETRY_AUDIO)
            weak, _ = evaluate.judge_answer("Ich komme aus Usbekistan", 0.9, turn, "Q", pron.ProviderPron("azure", 30, 50, 100, 50, True, []), None, TH)
            self.assertEqual((weak.outcome, weak.slots), (config.RETRY_PRONUNCIATION, {"country": "Usbekistan"}))
            free, _ = evaluate.judge_answer("Ich spiele gern Fußball", 0.9, T(accepted=[], intent="HOBBIES"), "Hobbys?", None, None, TH)
            self.assertEqual(free.outcome, config.ACCEPT, "an open question accepts any real phrase")

    def test_tutor_may_accept_a_differently_worded_answer_but_never_without_a_valid_judgement(self):
        turn = T(accepted=["Ich komme aus {country}"], intent="COUNTRY", slot="country", text_de="Ich komme aus Usbekistan.")
        with mock.patch.object(evaluate.tutor, "available", return_value=True), mock.patch.object(evaluate.tutor, "judge") as judge:
            judge.return_value = {"answers_question": True, "grammar_ok": True, "corrected": "", "note_uz": "", "slot_value": "Usbekistan"}
            ok, _ = evaluate.judge_answer("Meine Heimat ist Usbekistan", 0.9, turn, "Woher kommst du?", None, None, TH)
            self.assertEqual((ok.outcome, ok.by, ok.slots), (config.ACCEPT, "tutor", {"country": "Usbekistan"}))
            judge.return_value = {"answers_question": True, "grammar_ok": False, "corrected": "Ich komme aus Usbekistan.", "note_uz": "Fe'l: komme.", "slot_value": ""}
            fix, _ = evaluate.judge_answer("Ich kommen Usbekistan", 0.9, turn, "Woher kommst du?", None, None, TH)
            self.assertEqual((fix.outcome, fix.corrected), (config.RETRY_ANSWER, "Ich komme aus Usbekistan."))
            judge.return_value = None  # provider failed: the rules decide
            fall, _ = evaluate.judge_answer("Meine Heimat ist Usbekistan", 0.9, turn, "Woher kommst du?", None, None, TH)
            self.assertEqual(fall.outcome, config.RETRY_ANSWER)

    def test_typed_answers_skip_audio_checks_and_cap_the_score(self):
        verdict, assessment = evaluate.judge_repeat("Ich komme aus Usbekistan", None, self.TARGET, None, None, TH, typed=True)
        self.assertEqual((verdict.outcome, assessment.basis), (config.ACCEPT, "text_only"))
        self.assertEqual(evaluate.turn_score(config.ACCEPT, 0, True), 70)
        self.assertEqual(evaluate.turn_score(config.ACCEPT, 0, False), 100)
        self.assertEqual(evaluate.turn_score(config.ACCEPT, 2, False), 70)
        self.assertEqual(evaluate.turn_score(config.ACCEPT, 9, False), 55)
        self.assertEqual(evaluate.turn_score(config.ASSISTED, 3, False), 25)


class TestTutorValidation(unittest.TestCase):
    def test_unconfigured_or_malformed_tutor_returns_none(self):
        from app.services.dialog import tutor

        with mock.patch.object(tutor.settings, "GEMINI_API_KEY", ""):
            self.assertIsNone(tutor.judge("Frage", "NAME", "Anna"))
        with mock.patch.object(tutor.settings, "GEMINI_API_KEY", "x"), mock.patch.object(tutor.settings, "DIALOG_TUTOR_ENABLED", True), mock.patch.object(tutor, "_call", return_value={"answers_question": "yes"}):
            self.assertIsNone(tutor.judge("Frage", "NAME", "Anna"))
        with mock.patch.object(tutor.settings, "GEMINI_API_KEY", "x"), mock.patch.object(tutor.settings, "DIALOG_TUTOR_ENABLED", True), mock.patch.object(tutor, "_call", side_effect=RuntimeError("boom")):
            self.assertIsNone(tutor.judge("Frage", "NAME", "Anna"))
        with mock.patch.object(tutor.settings, "GEMINI_API_KEY", "x"), mock.patch.object(tutor.settings, "DIALOG_TUTOR_ENABLED", True), mock.patch.object(tutor, "_call", return_value={"answers_question": True, "grammar_ok": True, "slot_value": "x" * 99}):
            self.assertEqual(len(tutor.judge("Frage", "NAME", "Anna")["slot_value"]), 40)


class TestAudioChecks(unittest.TestCase):
    def test_wav_is_validated_by_content_and_declared_type(self):
        mime, seconds = audio.check_upload(wav(1.0), "audio/wav")
        self.assertEqual(mime, "audio/wav")
        self.assertAlmostEqual(seconds, 1.0, places=2)
        self.assertEqual(audio.check_upload(wav(1.0), "audio/x-wav")[0], "audio/wav")
        self.assertEqual(audio.check_upload(wav(1.0), None)[0], "audio/wav")

    def test_bad_uploads_are_rejected_with_codes(self):
        def code(data, declared="audio/wav"):
            with self.assertRaises(HTTPException) as ctx:
                audio.check_upload(data, declared)
            return ctx.exception.status_code, ctx.exception.detail

        self.assertEqual(code(b"RIFF" + b"\x00" * 10), (400, "AUDIO_TOO_SHORT"))
        self.assertEqual(code(b"<html>" + b"x" * 2000), (415, "AUDIO_FORMAT_UNSUPPORTED"))
        self.assertEqual(code(wav(1.0), "audio/mpeg"), (415, "AUDIO_TYPE_MISMATCH"))
        self.assertEqual(code(wav(config.MAX_AUDIO_SECONDS + 2)), (413, "AUDIO_TOO_LONG"))
        self.assertEqual(code(b"RIFF" + b"\x00" * (config.MAX_AUDIO_BYTES + 1)), (413, "AUDIO_TOO_LARGE"))
        self.assertEqual(code(wav(0.05, 16000) + b"\x00" * 800), (400, "AUDIO_TOO_SHORT"))

    def test_other_containers_are_recognised_by_signature(self):
        self.assertEqual(audio.check_upload(b"OggS" + b"\x00" * 1000, "audio/ogg")[0], "audio/ogg")
        self.assertEqual(audio.check_upload(b"\x1a\x45\xdf\xa3" + b"\x00" * 1000, "audio/webm;codecs=opus")[0], "audio/webm")
        self.assertEqual(audio.check_upload(b"\x00\x00\x00\x18ftypM4A " + b"\x00" * 1000, "audio/mp4")[0], "audio/mp4")

    def test_pcm_wrapper_makes_a_playable_wav(self):
        data = audio.pcm_to_wav(b"\x00\x00" * 24000, 24000)
        self.assertEqual(audio.wav_info(data)[:3], (1, 24000, 16))
        self.assertAlmostEqual(audio.wav_info(data)[3], 1.0, places=2)


class TestProviders(unittest.TestCase):
    def test_tts_chain_prefers_the_chosen_configured_provider_then_the_others(self):
        with mock.patch.object(providers.local_tts, "available", return_value=False), mock.patch.object(providers.settings, "GEMINI_API_KEY", "g"), mock.patch.object(providers.settings, "OPENAI_API_KEY", "o"), mock.patch.object(providers.settings, "GOOGLE_TTS_API_KEY", ""):
            self.assertEqual(providers.tts_chain("openai"), ["openai", "gemini"])
            self.assertEqual(providers.tts_chain(""), ["gemini", "openai"])
            self.assertEqual(providers.tts_chain("google"), ["gemini", "openai"], "an unconfigured choice is skipped")
            self.assertEqual(providers.tts_chain("browser"), [], "browser = no server audio")
        with mock.patch.object(providers.local_tts, "available", return_value=False), mock.patch.object(providers.settings, "GEMINI_API_KEY", ""), mock.patch.object(providers.settings, "OPENAI_API_KEY", ""), mock.patch.object(providers.settings, "GOOGLE_TTS_API_KEY", ""):
            self.assertEqual(providers.tts_chain(""), [])

    def test_gemini_tts_wraps_pcm_in_wav_and_sends_the_key_only_to_google(self):
        pcm = base64.b64encode(b"\x01\x00" * 4000).decode()
        reply = json.dumps({"candidates": [{"content": {"parts": [{"inlineData": {"mimeType": "audio/L16;codec=pcm;rate=24000", "data": pcm}}]}}]}).encode()
        with mock.patch.object(providers.settings, "GEMINI_API_KEY", "secret-g"), mock.patch.object(providers, "http_post", return_value=reply) as post:
            data, mime, used = providers.synthesize("Hallo!", ["gemini"], "Kore", True)
        self.assertEqual((mime, used, audio.sniff(data)), ("audio/wav", "gemini", "wav"))
        url, body = post.call_args[0][0], json.loads(post.call_args[0][1])
        self.assertTrue(url.startswith("https://generativelanguage.googleapis.com/"))
        self.assertIn("Hallo!", body["contents"][0]["parts"][0]["text"])
        self.assertEqual(body["generationConfig"]["responseModalities"], ["AUDIO"])
        self.assertNotIn("secret-g", url, "the key travels in the x-goog-api-key header, never in the URL")
        self.assertEqual(post.call_args[0][2]["x-goog-api-key"], "secret-g")
        self.assertEqual(body["generationConfig"]["speechConfig"]["voiceConfig"]["prebuiltVoiceConfig"]["voiceName"], "Kore")

    def test_gemini_tts_ignores_foreign_voices_and_rejects_unsupported_models(self):
        pcm = base64.b64encode(b"\x01\x00" * 4000).decode()
        reply = json.dumps({"candidates": [{"content": {"parts": [{"inlineData": {"mimeType": "audio/L16;codec=pcm;rate=24000", "data": pcm}}]}}]}).encode()
        with mock.patch.object(providers.settings, "GEMINI_API_KEY", "g"), mock.patch.object(providers, "http_post", return_value=reply) as post:
            providers.synthesize("Hallo", ["gemini"], "nova", False)  # an OpenAI voice name must not reach Gemini
            self.assertEqual(json.loads(post.call_args[0][1])["generationConfig"]["speechConfig"]["voiceConfig"]["prebuiltVoiceConfig"]["voiceName"], "Kore")
        with mock.patch.object(providers.settings, "GEMINI_API_KEY", "g"), mock.patch.object(providers.settings, "DIALOG_GEMINI_TTS_MODEL", "gemini-3.1-flash-tts"), \
                mock.patch.object(providers, "http_post") as post:
            with self.assertRaises(providers.ProviderError):
                providers.synthesize("Hallo", ["gemini"])
            post.assert_not_called()  # no paid call with a model whose API this adapter does not implement

    def test_gemini_tts_unreadable_or_empty_answers_are_provider_errors(self):
        with mock.patch.object(providers.settings, "GEMINI_API_KEY", "g"):
            for reply in (b"{}", b"not json", json.dumps({"candidates": [{"content": {"parts": [{"inlineData": {"mimeType": "audio/L16;rate=24000", "data": "AAAA"}}]}}]}).encode()):
                with mock.patch.object(providers, "http_post", return_value=reply), self.assertRaises(providers.ProviderError):
                    providers.synthesize("Hallo", ["gemini"])

    def test_openai_tts_request_shape(self):
        mp3 = b"\xff\xfb" + b"\x00" * 900
        with mock.patch.object(providers.settings, "OPENAI_API_KEY", "sk-secret"), mock.patch.object(providers.settings, "DIALOG_OPENAI_TTS_MODEL", "gpt-4o-mini-tts"), \
                mock.patch.object(providers, "http_post", return_value=mp3) as post:
            providers.synthesize("Hallo", ["openai"], "Kore", True)
            url, body, headers = post.call_args[0][:3]
            sent = json.loads(body)
            self.assertEqual(url, "https://api.openai.com/v1/audio/speech")
            self.assertEqual(headers["Authorization"], "Bearer sk-secret")
            self.assertEqual((sent["model"], sent["voice"], sent["response_format"], sent["input"]), ("gpt-4o-mini-tts", "nova", "mp3", "Hallo"))
            self.assertIn("instructions", sent)
            self.assertNotIn("speed", sent)
        with mock.patch.object(providers.settings, "OPENAI_API_KEY", "o"), mock.patch.object(providers.settings, "DIALOG_OPENAI_TTS_MODEL", "tts-1"), \
                mock.patch.object(providers, "http_post", return_value=mp3) as post:
            providers.synthesize("Hallo", ["openai"], "shimmer", True)
            sent = json.loads(post.call_args[0][1])
            self.assertEqual((sent["speed"], sent["voice"]), (0.85, "shimmer"))
            self.assertNotIn("instructions", sent)

    def test_google_tts_request_shape_and_voice_whitelist(self):
        reply = json.dumps({"audioContent": base64.b64encode(b"\xff\xfb" + b"\x00" * 900).decode()}).encode()
        with mock.patch.object(providers.settings, "GOOGLE_TTS_API_KEY", "g-secret"), mock.patch.object(providers, "http_post", return_value=reply) as post:
            data, mime, used = providers.synthesize("Hallo", ["google"], "de-DE-Neural2-F", True)  # a voice that does not exist for de-DE -> default
            url, body, headers = post.call_args[0][:3]
            sent = json.loads(body)
        self.assertEqual((mime, used), ("audio/mpeg", "google"))
        self.assertEqual(url, "https://texttospeech.googleapis.com/v1/text:synthesize")
        self.assertEqual(headers["X-Goog-Api-Key"], "g-secret")
        self.assertEqual((sent["voice"], sent["audioConfig"]), ({"languageCode": "de-DE", "name": "de-DE-Neural2-G"}, {"audioEncoding": "MP3", "speakingRate": 0.85}))
        with mock.patch.object(providers.settings, "GOOGLE_TTS_API_KEY", "g"), mock.patch.object(providers, "http_post", return_value=b'{"error": {}}'), self.assertRaises(providers.ProviderError):
            providers.synthesize("Hallo", ["google"])

    def test_http_errors_never_carry_the_key(self):
        import urllib.error

        err = urllib.error.HTTPError("https://x/?key=secret-k", 403, "Forbidden", {}, None)
        with mock.patch.object(providers.urllib.request, "urlopen", side_effect=err):
            with self.assertRaises(providers.ProviderError) as ctx:
                providers.http_post("https://x/?key=secret-k", b"{}", {"x-goog-api-key": "secret-k"})
        self.assertEqual(str(ctx.exception), "HTTP 403")
        with mock.patch.object(providers.urllib.request, "urlopen", side_effect=TimeoutError("secret-k timed out")):
            with self.assertRaises(providers.ProviderError) as ctx:
                providers.http_post("https://x", b"{}", {})
        self.assertNotIn("secret-k", str(ctx.exception))

    def test_tts_falls_back_to_the_next_provider_and_reports_when_all_fail(self):
        def post(url, body, headers, timeout=30):
            if "generativelanguage" in url:
                raise providers.ProviderError("HTTP 429")
            return b"\xff\xfb" + b"\x00" * 900

        with mock.patch.object(providers.settings, "GEMINI_API_KEY", "g"), mock.patch.object(providers.settings, "OPENAI_API_KEY", "o"), mock.patch.object(providers, "http_post", side_effect=post):
            data, mime, used = providers.synthesize("Hallo", ["gemini", "openai"])
            self.assertEqual((mime, used), ("audio/mpeg", "openai"))
        with mock.patch.object(providers.settings, "GEMINI_API_KEY", "g"), mock.patch.object(providers, "http_post", side_effect=providers.ProviderError("HTTP 500")):
            with self.assertRaises(providers.ProviderError):
                providers.synthesize("Hallo", ["gemini"])
        with self.assertRaises(providers.ProviderError):
            providers.synthesize("Hallo", [])

    def test_azure_adapter_parses_scores_and_phonemes_and_never_logs_the_key(self):
        reply = json.dumps({"NBest": [{"PronunciationAssessment": {"AccuracyScore": 83.4, "FluencyScore": 90, "CompletenessScore": 100, "ProsodyScore": 71},
                                       "Words": [{"Word": "ich", "PronunciationAssessment": {"AccuracyScore": 60, "ErrorType": "Mispronunciation"},
                                                  "Phonemes": [{"Phoneme": "ç", "PronunciationAssessment": {"AccuracyScore": 35}}]}]}]}).encode()
        with mock.patch.object(providers.settings, "AZURE_SPEECH_KEY", "azure-secret"), mock.patch.object(providers.settings, "AZURE_SPEECH_REGION", "westeurope"), \
                mock.patch.object(providers, "http_post", return_value=reply) as post:
            got = providers.assess_pronunciation("azure", wav(), "Ich heiße Anna")
        self.assertEqual((got.accuracy, got.fluency, got.completeness, got.prosody, got.phoneme_level), (83, 90, 100, 71, True))
        url, _, headers = post.call_args[0][:3]
        self.assertIn("westeurope.stt.speech.microsoft.com", url)
        config_sent = json.loads(base64.b64decode(headers["Pronunciation-Assessment"]))
        self.assertEqual((config_sent["ReferenceText"], config_sent["Granularity"]), ("Ich heiße Anna", "Phoneme"))

    def test_azure_adapter_reads_the_flat_response_variant_and_skips_free_answers(self):
        flat = json.dumps({"NBest": [{"AccuracyScore": 70.0, "FluencyScore": 65, "CompletenessScore": 100, "PronScore": 72,
                                      "Words": [{"Word": "Anna", "AccuracyScore": 55, "ErrorType": "None", "Phonemes": [{"Phoneme": "a", "AccuracyScore": 40}]}]}]}).encode()
        with mock.patch.object(providers.settings, "AZURE_SPEECH_KEY", "k"), mock.patch.object(providers.settings, "AZURE_SPEECH_REGION", "westeurope"), \
                mock.patch.object(providers, "http_post", return_value=flat) as post:
            got = providers.assess_pronunciation("azure", wav(), "Ich heiße Anna")
            self.assertEqual((got.accuracy, got.fluency, got.completeness, got.prosody), (70, 65, 100, None))
            self.assertEqual((got.words[0]["accuracy"], got.words[0]["phonemes"][0]["accuracy"]), (55, 40))
            post.reset_mock()
            self.assertIsNone(providers.assess_pronunciation("azure", wav(), None), "the REST API needs a reference text: a free answer is not sent")
            self.assertIsNone(providers.assess_pronunciation("azure", wav(), ""))
            post.assert_not_called()
        with mock.patch.object(providers.settings, "AZURE_SPEECH_KEY", "k"), mock.patch.object(providers.settings, "AZURE_SPEECH_REGION", "r"), \
                mock.patch.object(providers, "http_post", return_value=b'{"RecognitionStatus": "NoMatch"}'):
            self.assertIsNone(providers.assess_pronunciation("azure", wav(), "Hallo"), "an answer without NBest degrades to the word comparison")

    def test_pronunciation_provider_degrades_to_none_when_unconfigured_or_failing(self):
        self.assertIsNone(providers.assess_pronunciation("none", wav(), "x"))
        with mock.patch.object(providers.settings, "AZURE_SPEECH_KEY", ""):
            self.assertEqual(providers.pron_provider_name("azure"), "none")
            self.assertIsNone(providers.assess_pronunciation("azure", wav(), "x"))
        with mock.patch.object(providers.settings, "AZURE_SPEECH_KEY", "k"), mock.patch.object(providers.settings, "AZURE_SPEECH_REGION", "r"), \
                mock.patch.object(providers, "http_post", side_effect=providers.ProviderError("HTTP 401")):
            self.assertIsNone(providers.assess_pronunciation("azure", wav(), "x"))
            self.assertIsNone(providers.assess_pronunciation("azure", b"OggS" + b"\x00" * 900, "x"), "Azure needs WAV")

    def test_stt_temp_file_is_deleted_and_provider_errors_are_wrapped(self):
        from app.services.speech.speech_to_text_service import SpeechToTextError, TranscriptionResult

        seen = {}

        class Fake:
            def __init__(self, provider=None, model=None):
                seen["provider"] = provider

            def transcribe(self, path, content_type=None, language="de", duration_seconds=None):
                seen["path"], seen["bytes"] = path, path.read_bytes()
                return TranscriptionResult("Hallo", "de", 1.0, 0.9, "fake", {"intelligibility": "hoch"})

        with mock.patch("app.services.speech.speech_to_text_service.SpeechToTextService", Fake):
            heard = providers.transcribe(wav(), "audio/wav", "groq")
        self.assertEqual((heard.text, heard.confidence, seen["provider"]), ("Hallo", 0.9, "groq"))
        self.assertFalse(seen["path"].exists(), "the recording is never kept")
        self.assertEqual(seen["bytes"][:4], b"RIFF")

        class Broken(Fake):
            def transcribe(self, *a, **k):
                raise SpeechToTextError("GEMINI_API_KEY is not configured.")

        with mock.patch("app.services.speech.speech_to_text_service.SpeechToTextService", Broken), mock.patch.object(providers.settings, "DIALOG_STT_PROVIDER", ""), self.assertRaises(providers.ProviderError):
            providers.transcribe(wav(), "audio/wav", "gemini")


class TestSettingsAndTts(unittest.TestCase):
    def test_settings_validation_defaults_and_layering(self):
        self.assertEqual((config.DEFAULTS["max_retries"], config.DEFAULTS["accept_accuracy"], config.DEFAULTS["tts_speed"]), (3, 75, "slow"))
        self.assertFalse(settings_store._valid("max_retries", True))
        self.assertFalse(settings_store._valid("max_retries", 99))
        self.assertFalse(settings_store._valid("tts_provider", "elevenlabs"))
        self.assertTrue(settings_store._valid("pron_provider", "azure"))
        base = {**config.DEFAULTS}
        self.assertEqual(settings_store.thresholds(base, {"accept_accuracy": 60}, {"max_retries": 2})["accept_accuracy"], 60)
        self.assertEqual(settings_store.thresholds(base, {"accept_accuracy": 60}, {"max_retries": 2})["max_retries"], 2)
        self.assertEqual(settings_store.thresholds(base, {"accept_accuracy": 5}, {"bogus": 1}), {k: base[k] for k in config.PRON_KEYS}, "invalid / unknown overrides are ignored")

    def test_throttle_is_per_user_and_bucket(self):
        with mock.patch.dict(config.THROTTLE, {"answer": (2, 10.0)}):
            settings_store.reset_throttles()
            settings_store.throttle("u1", "answer")
            settings_store.throttle("u1", "answer")
            with self.assertRaises(HTTPException) as ctx:
                settings_store.throttle("u1", "answer")
            self.assertEqual(ctx.exception.status_code, 429)
            settings_store.throttle("u2", "answer")
        settings_store.reset_throttles()

    def test_phrases_have_both_languages_and_the_required_bot_lines(self):
        for code, (de, uz) in config.PHRASES.items():
            self.assertTrue(de and uz, code)
        for line in ("Bitte wiederhole den Satz.", "Sehr gut!", "Das ist richtig!", "Prima! Weiter geht's!", "Hör gut zu.", "Versuch es noch einmal."):
            self.assertIn(line, [de for de, _ in config.PHRASES.values()])

    def test_tts_cache_key_depends_on_text_voice_and_speed(self):
        self.assertEqual(tts.cache_key("Hallo", "Kore", True), tts.cache_key(" Hallo ", "Kore", True))
        self.assertNotEqual(tts.cache_key("Hallo", "Kore", True), tts.cache_key("Hallo", "Kore", False))
        self.assertNotEqual(tts.cache_key("Hallo", "Kore", True), tts.cache_key("Hallo!", "Kore", True))


if __name__ == "__main__":
    unittest.main()
