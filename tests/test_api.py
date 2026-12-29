import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlmodel import Session, select

import database
import main
from models import ProviderCredential, User
from security import decrypt_api_key, encrypt_api_key, rate_limiter, sanitize_error_message
from seed import seed_database
from services.byok_service import AIResult


class GripC0reEcosystemTests(unittest.TestCase):
    def setUp(self):
        rate_limiter.reset()
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmpdir.name) / "test.db"
        self.test_engine = database._make_engine(f"sqlite:///{self.db_path.as_posix()}")
        database.create_db_and_tables(self.test_engine)
        with Session(self.test_engine) as s:
            seed_database(s)

        def override_session():
            with Session(self.test_engine) as s:
                yield s

        main.app.dependency_overrides[database.get_session] = override_session
        self.client = TestClient(main.app)

    def tearDown(self):
        main.app.dependency_overrides.clear()
        self.test_engine.dispose()
        self.tmpdir.cleanup()

    def _register(self, username: str, email: str, password: str = "StrongPass123!"):
        r = self.client.post("/api/auth/register", json={"username": username, "email": email, "password": password})
        self.assertEqual(r.status_code, 201, r.text)
        return r.json()

    def _promote_role(self, username: str, role: str):
        with Session(self.test_engine) as s:
            u = s.exec(select(User).where(User.username == username)).first()
            u.role = role
            s.add(u)
            s.commit()

    def test_auth_lifecycle_verify_reset_and_logout(self):
        reg = self._register("alice", "alice@example.org")
        self.assertEqual(reg["user"]["role"], "member")
        self.assertNotIn("hashed_password", reg["user"])
        token = reg["dev_verify_token"]

        # Verify email token works once and rejects reuse
        v1 = self.client.post("/api/auth/verify-email", json={"token": token})
        self.assertEqual(v1.status_code, 200)
        v2 = self.client.post("/api/auth/verify-email", json={"token": token})
        self.assertEqual(v2.status_code, 400)

        # Logout revokes session
        self.assertEqual(self.client.post("/api/auth/logout").status_code, 200)
        self.assertFalse(self.client.get("/api/auth/me").json()["authenticated"])

        # Forgot & reset password
        fp = self.client.post("/api/auth/forgot-password", json={"email": "alice@example.org"}).json()
        rp = self.client.post("/api/auth/reset-password", json={"token": fp["dev_reset_token"], "new_password": "NewStrongPassword!9"})
        self.assertEqual(rp.status_code, 200)

        # Old password fails, new password works
        bad = self.client.post("/api/auth/login", json={"email_or_username": "alice", "password": "StrongPass123!"})
        self.assertEqual(bad.status_code, 401)
        good = self.client.post("/api/auth/login", json={"email_or_username": "alice", "password": "NewStrongPassword!9"})
        self.assertEqual(good.status_code, 200)

    def test_rbac_and_private_isolation(self):
        # Guest cannot mutate trays or view admin queue
        self.assertEqual(self.client.post("/api/trays", json={"name": "Nope"}).status_code, 401)
        self.assertEqual(self.client.get("/api/admin/queue").status_code, 401)

        u1 = self._register("alice", "alice@example.org")["user"]
        tray = self.client.post("/api/trays", json={"name": "Alice Secret Tray"}).json()
        self.client.post("/api/auth/logout")

        # Register Bob — Bob cannot read Alice's private tray or user record
        self._register("bob", "bob@example.org")
        self.assertEqual(self.client.get("/api/trays", params={"user_id": u1["id"]}).status_code, 403)
        self.assertEqual(self.client.get(f"/api/users/{u1['id']}").status_code, 403)
        self.assertEqual(self.client.delete(f"/api/trays/{tray['id']}").status_code, 404)
        self.assertEqual(self.client.get("/api/admin/queue").status_code, 403)

    def test_full_journey_investigation_reward_idempotency_and_redemption(self):
        # 1. Alice registers & submits an investigation
        self._register("alice", "alice@example.org")
        inv = self.client.post(
            "/api/investigations",
            json={
                "problem_slug": "sensorless-foc-low-speed",
                "title": "Measured HFI Angle Error at 0 RPM",
                "domain": "Power & Control",
                "objective": "Quantify saliency signal-to-noise ratio on a low-cost BLDC motor.",
                "methodology": "Indexed rotor with temporary magnetic encoder across 360 electrical degrees.",
                "tools_components": ["BLDC motor", "FOC driver"],
                "results": "Repeatable 2x saliency harmonic visible above noise floor.",
                "submit_for_review": True,
            },
        )
        self.assertEqual(inv.status_code, 201)
        inv_slug = inv.json()["slug"]

        # Self-review blocked
        self_rev = self.client.post(
            f"/api/investigations/{inv_slug}/reviews",
            json={"decision": "comment", "technical_accuracy": 5, "reproducibility": 5, "comment": "Self"},
        )
        self.assertEqual(self_rev.status_code, 400)
        self.client.post("/api/auth/logout")

        # 2. Moderator approves -> awards Alice +150 XP / +60 GP + unlocks achievements
        self._register("mod_eng", "mod@example.org")
        self._promote_role("mod_eng", "moderator")
        rev1 = self.client.post(
            f"/api/investigations/{inv_slug}/reviews",
            json={"decision": "approve", "technical_accuracy": 5, "reproducibility": 5, "comment": "Reproducible and honest."},
        )
        self.assertEqual(rev1.status_code, 201)
        self.assertEqual(rev1.json()["author_reward"]["xp_awarded"], 150)
        self.assertEqual(rev1.json()["author_reward"]["gp_awarded"], 60)

        # Duplicate approve MUST NOT duplicate XP/GP
        rev2 = self.client.post(
            f"/api/investigations/{inv_slug}/reviews",
            json={"decision": "approve", "technical_accuracy": 5, "reproducibility": 5, "comment": "Double click test"},
        )
        self.assertTrue(rev2.json()["author_reward"]["duplicate"])
        self.assertEqual(rev2.json()["author_reward"]["xp_awarded"], 0)
        self.client.post("/api/auth/logout")

        # 3. Alice verifies balance (60 base + 15 first_signal + 25 bench_documenter = 100 GP) & redeems atomically
        self.client.post("/api/auth/login", json={"email_or_username": "alice", "password": "StrongPass123!"})
        ov = self.client.get("/api/rewards/overview").json()
        self.assertGreaterEqual(ov["gp_balance"], 60)
        self.assertGreaterEqual(ov["level"]["xp_total"], 150)

        # Cannot redeem reward exceeding balance
        too_expensive = self.client.post("/api/rewards/event-office-hours/redeem", json={"idempotency_key": "too-exp-1"})
        self.assertEqual(too_expensive.status_code, 400)

        # Redeem 50 GP badge twice with same idempotency key -> only charged once
        bal_before = ov["gp_balance"]
        rd1 = self.client.post("/api/rewards/badge-founding-fellow/redeem", json={"idempotency_key": "redeem-abc-123"})
        self.assertEqual(rd1.status_code, 200)
        rd2 = self.client.post("/api/rewards/badge-founding-fellow/redeem", json={"idempotency_key": "redeem-abc-123"})
        self.assertEqual(rd2.status_code, 200)
        self.assertEqual(rd1.json()["redemption_id"], rd2.json()["redemption_id"])
        self.assertEqual(rd2.json()["gp_balance"], bal_before - 50)

        # Public profile reflects approved investigation & achievements
        prof = self.client.get("/api/profiles/alice").json()
        self.assertEqual(prof["stats"]["approved_investigations"], 1)
        self.assertGreaterEqual(prof["stats"]["achievements_unlocked"], 2)

    def test_byok_encryption_masking_no_fallback_and_mocked_assist(self):
        secret_key = "AIzaSyTestSecretKeyNeverExpose9999"
        # Sanity test Fernet & error scrubbing
        ct = encrypt_api_key(secret_key)
        self.assertNotIn(secret_key, ct)
        self.assertEqual(decrypt_api_key(ct), secret_key)
        self.assertNotIn(secret_key, sanitize_error_message(f"failed key={secret_key}", secret_key))

        self._register("byok_user", "byok@example.org")

        # Missing key NEVER falls back to platform keys
        no_key = self.client.post(
            "/api/byok/assist",
            json={"provider": "gemini", "task_type": "explain", "prompt": "Explain back-EMF observers."},
        )
        self.assertEqual(no_key.status_code, 400)

        # Save key — response & list & DB must never leak plaintext
        saved = self.client.post(
            "/api/byok/credentials",
            json={"provider": "gemini", "api_key": secret_key, "preferred_model": "gemini-2.0-flash"},
        )
        self.assertEqual(saved.status_code, 200)
        self.assertNotIn(secret_key, saved.text)
        self.assertTrue(saved.json()["key_mask"].endswith("9999"))

        with Session(self.test_engine) as s:
            row = s.exec(select(ProviderCredential)).first()
            self.assertNotIn(secret_key, row.encrypted_api_key)

        # Mock external Gemini REST call to verify full pipeline + usage recording
        fake_res = AIResult(text="Back-EMF scales with angular velocity.", model="gemini-2.0-flash", provider="gemini", input_tokens=40, output_tokens=20, latency_ms=112)
        with patch("services.byok_service.GeminiAdapter.generate", return_value=fake_res):
            assist = self.client.post(
                "/api/byok/assist",
                json={"provider": "gemini", "task_type": "explain", "prompt": "Explain back-EMF scaling.", "problem_slug": "sensorless-foc-low-speed"},
            )
        self.assertEqual(assist.status_code, 200)
        self.assertEqual(assist.json()["provider"], "gemini")
        self.assertEqual(assist.json()["input_tokens"], 40)
        self.assertNotIn(secret_key, assist.text)

        usage = self.client.get("/api/byok/usage").json()
        self.assertEqual(len(usage), 1)
        self.assertEqual(usage[0]["status"], "ok")

        # Account deletion purges encrypted credentials
        self.assertEqual(self.client.delete("/api/auth/account").status_code, 200)
        with Session(self.test_engine) as s:
            self.assertIsNone(s.exec(select(ProviderCredential)).first())

    def test_dossier_word_limit_and_graphics_preview_api(self):
        # Preview valid diagram
        ok_prev = self.client.post(
            "/api/graphics/preview",
            json={
                "spec": {
                    "schema_version": "1.0",
                    "visual_type": "flowchart",
                    "title": "Test Loop",
                    "description": "Simple validated flow.",
                    "nodes": [{"id": "in", "label": "Input"}, {"id": "out", "label": "Output"}],
                }
            },
        )
        self.assertEqual(ok_prev.status_code, 200)
        self.assertIn("<svg", ok_prev.json()["svg"])

        # Preview invalid diagram rejected with 422
        bad_prev = self.client.post("/api/graphics/preview", json={"spec": {"visual_type": "nope"}})
        self.assertEqual(bad_prev.status_code, 422)

        # Register and test 800-word hard limit enforcement
        self._register("author_eng", "author@example.org")
        too_long = "word " * 820
        rejected = self.client.post(
            "/api/problems",
            json={
                "title": "Way Too Long Dossier",
                "domain": "Systems",
                "statement": "Concise summary statement here.",
                "background": too_long,
                "why_it_matters": "Important test.",
            },
        )
        self.assertEqual(rejected.status_code, 422)
        self.assertIn("800-word", rejected.json()["detail"])

        # Valid concise dossier + attach visual succeeds
        created = self.client.post(
            "/api/problems",
            json={
                "title": "Concise Dossier With Visual",
                "domain": "Embedded Systems",
                "statement": "Short clear overview of a real timing constraint.",
                "background": "Explains the core hardware and firmware interaction concisely.",
                "why_it_matters": "Helps engineers decide quickly whether to run a bench check.",
            },
        )
        self.assertEqual(created.status_code, 201)
        slug = created.json()["slug"]
        vis = self.client.post(
            f"/api/problems/{slug}/visuals",
            json={
                "placement": "how_it_works",
                "spec": {
                    "schema_version": "1.0",
                    "visual_type": "flowchart",
                    "title": "Timing Path",
                    "description": "Interrupt to pin toggle path.",
                    "nodes": [{"id": "irq", "label": "IRQ"}, {"id": "pin", "label": "GPIO"}],
                },
            },
        )
        self.assertEqual(vis.status_code, 201)
        detail = self.client.get(f"/api/problems/{slug}").json()
        self.assertEqual(len(detail["visuals"]), 1)
        self.assertIn("<svg", detail["visuals"][0]["svg"])

    def test_v050_router_parity_and_all_templates_preview(self):
        health = self.client.get("/api/health")
        self.assertEqual(health.status_code, 200)
        self.assertEqual(health.json()["version"], "0.5.0")

        # Verify unauthenticated RBAC boundaries stay locked after router split
        for protected in ("/api/admin/queue", "/api/byok/credentials", "/api/users"):
            r = self.client.get(protected)
            self.assertEqual(r.status_code, 401, f"Expected 401 on {protected}")

        # Verify all 6 templates round-trip cleanly through /api/graphics/preview
        tpl_res = self.client.get("/api/graphics/templates")
        self.assertEqual(tpl_res.status_code, 200)
        templates = tpl_res.json()["templates"]
        self.assertEqual(len(templates), 6)
        for tpl in templates:
            prev = self.client.post("/api/graphics/preview", json={"spec": tpl["spec"]})
            self.assertEqual(prev.status_code, 200, f"Template {tpl['id']} failed preview: {prev.text}")
            body = prev.json()
            self.assertTrue(body["valid"])
            self.assertIn("<svg", body["svg"])

        # Verify v0.5.0 shell & ES module assets load
        home = self.client.get("/")
        self.assertEqual(home.status_code, 200)
        self.assertIn('href="#/explore"', home.text)
        self.assertIn('href="#/workbench"', home.text)
        self.assertIn('href="#/challenges"', home.text)
        self.assertNotIn('href="#/map"', home.text)
        self.assertIn("/static/js/main.js?v=0.5.6", home.text)

    def test_onboarding_and_personalized_feed(self):
        self._register("curious_dev", "curious@example.org")
        me_before = self.client.get("/api/auth/me").json()
        self.assertFalse(me_before["profile"]["onboarding_completed"])

        # Complete onboarding targeting RF & Comms
        ob = self.client.post(
            "/api/profiles/me/onboarding",
            json={
                "interests": ["RF & Comms"],
                "preferred_scope": "targeted",
                "goal": "build",
                "skipped": False,
            },
        )
        self.assertEqual(ob.status_code, 200)
        self.assertTrue(ob.json()["onboarding_completed"])
        self.assertEqual(ob.json()["interests"], ["RF & Comms"])
        self.assertEqual(ob.json()["goal"], "build")

        # Personalized problems list boosts RF & Comms to top
        curated = self.client.get("/api/problems?personalized=true").json()
        self.assertGreater(len(curated), 0)
        self.assertEqual(curated[0]["domain"], "RF & Comms")

        # Personalized signals list also floats RF & Comms first
        curated_sigs = self.client.get("/api/signals?personalized=true").json()
        self.assertGreater(len(curated_sigs), 0)
        self.assertEqual(curated_sigs[0]["domain"], "RF & Comms")

        # Verify onboarding.js serves cleanly
        js = self.client.get("/static/js/views/onboarding.js")
        self.assertEqual(js.status_code, 200)


if __name__ == "__main__":
    unittest.main()
