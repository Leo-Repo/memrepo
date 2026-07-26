import unittest

from memrepo.privacy import scan_text


class PrivacyScanTests(unittest.TestCase):
    def test_detects_realistic_token(self):
        fake_token = "AbCdEfGhIjKl" + "MnOpQrStUvWxYz123"
        findings = scan_text("Authorization: Bearer " + fake_token)
        self.assertEqual(findings[0].kind, "bearer-token")

    def test_ignores_placeholders(self):
        self.assertEqual(scan_text("Authorization: Bearer xxx"), [])
        self.assertEqual(scan_text("MAIMEMO_TOKEN=${MAIMEMO_TOKEN}"), [])

    def test_detects_phone(self):
        phone = "13800" + "138000"
        findings = scan_text("phone: " + phone)
        self.assertEqual(findings[0].kind, "china-phone")


if __name__ == "__main__":
    unittest.main()
