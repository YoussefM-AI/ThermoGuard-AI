"""
ThermoGuard AI - Encryption Unit & Integration Test Suite
Validates AES-256-GCM encryption at rest (SQLite alerts & system events)
and encrypted telemetry ingestion via POST /api/readings.
"""

import os
import sqlite3
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from backend.app import create_app
from backend.crypto import decrypt_json, decrypt_text, encrypt_json, encrypt_text, is_encrypted
from backend.database import get_alerts, get_system_events, init_db, insert_alert, insert_system_event


class TestThermoGuardCrypto(unittest.TestCase):
    def setUp(self):
        self.temp_db_fd, self.temp_db_path = tempfile.mkstemp(suffix=".db")
        init_db(self.temp_db_path)

    def tearDown(self):
        os.close(self.temp_db_fd)
        try:
            if os.path.exists(self.temp_db_path):
                os.remove(self.temp_db_path)
        except OSError:
            pass

    def test_aes_gcm_roundtrip_and_tamper_detection(self):
        secret = "Critical thermal spike 58.4C inside Cabinet #2"
        token = encrypt_text(secret)
        self.assertTrue(is_encrypted(token))
        self.assertNotIn("58.4", token)
        self.assertEqual(decrypt_text(token), secret)

        # Tampering with ciphertext must fail authentication tag check
        tampered = token[:-4] + ("AAAA" if token[-4:] != "AAAA" else "BBBB")
        with self.assertRaises(ValueError):
            decrypt_text(tampered)

    def test_legacy_plaintext_passthrough(self):
        legacy = "Legacy unencrypted alert message"
        self.assertFalse(is_encrypted(legacy))
        self.assertEqual(decrypt_text(legacy), legacy)

    def test_alerts_and_events_encrypted_at_rest(self):
        msg = "Sensitive cabinet diagnostic: fan failure detected"
        insert_alert("CRITICAL", msg, temperature=59.0, humidity=40.0, db_path=self.temp_db_path)
        insert_system_event("ADMIN_ACTION", "Operator rotated key", source="USER", db_path=self.temp_db_path)

        # Verify raw SQLite rows are encrypted
        conn = sqlite3.connect(self.temp_db_path)
        raw_alert_msg = conn.execute("SELECT message FROM alerts ORDER BY id DESC LIMIT 1").fetchone()[0]
        raw_event_desc = conn.execute("SELECT description FROM system_events ORDER BY id DESC LIMIT 1").fetchone()[0]
        conn.close()

        self.assertTrue(is_encrypted(raw_alert_msg))
        self.assertNotIn("fan failure", raw_alert_msg)
        self.assertTrue(is_encrypted(raw_event_desc))
        self.assertNotIn("rotated key", raw_event_desc)

        # Verify database helper functions transparently decrypt
        alerts = get_alerts(db_path=self.temp_db_path)
        self.assertEqual(alerts[0]["message"], msg)
        events = get_system_events(db_path=self.temp_db_path)
        self.assertEqual(events[0]["description"], "Operator rotated key")

    def test_encrypted_api_telemetry_ingestion(self):
        app = create_app(test_config={"TESTING": True, "DATABASE": self.temp_db_path})
        client = app.test_client()

        token = encrypt_json({"temperature": 27.3, "humidity": 48.1, "source": "HARDWARE"})
        self.assertEqual(decrypt_json(token)["temperature"], 27.3)

        resp = client.post("/api/readings", json={"encrypted_payload": token})
        self.assertEqual(resp.status_code, 201)
        data = resp.get_json()
        self.assertEqual(data["data"]["reading"]["temperature"], 27.3)

        # Invalid encrypted payload returns 400
        bad_resp = client.post("/api/readings", json={"encrypted_payload": "enc:v1:invalid!!!"})
        self.assertEqual(bad_resp.status_code, 400)


if __name__ == "__main__":
    unittest.main()
