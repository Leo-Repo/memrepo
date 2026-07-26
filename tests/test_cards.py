import unittest

from memrepo.cards import export_cards, validate_cards


class CardValidationTests(unittest.TestCase):
    def test_valid_card_passes(self):
        cards = [
            {
                "deck": "Deck",
                "card_type": "qa",
                "front": "Question?",
                "back": "Answer.",
                "source": {"title": "Public source"},
            }
        ]
        self.assertEqual(validate_cards(cards), [])

    def test_duplicate_and_privacy_fail(self):
        fake_token = "AbCdEfGhIjKl" + "MnOpQrStUvWxYz123"
        cards = [
            {
                "deck": "Deck",
                "card_type": "qa",
                "front": "Question?",
                "back": "Answer.",
                "source": {"title": "Public source"},
            },
            {
                "deck": "Deck",
                "card_type": "qa",
                "front": "Question?",
                "back": "Answer.",
                "source": {"title": "Public source"},
                "note": "Authorization: Bearer " + fake_token,
            },
        ]
        issues = validate_cards(cards)
        messages = " ".join(issue.message for issue in issues)
        self.assertIn("duplicate", messages)
        self.assertIn("bearer-token", messages)

    def test_export_markji(self):
        cards = [
            {
                "deck": "Deck",
                "chapter": "Chapter",
                "card_type": "qa",
                "front": "Question?",
                "back": "Answer.",
                "source": {"title": "Public source"},
            }
        ]
        rendered = export_cards(cards, "markji")
        self.assertIn("Q: Question?", rendered)
        self.assertIn("A: Answer.", rendered)


if __name__ == "__main__":
    unittest.main()
