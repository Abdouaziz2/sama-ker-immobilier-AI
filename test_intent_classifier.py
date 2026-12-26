
import unittest

from agent.intent_classifier import classifier_intention


class TestIntentClassifier(unittest.TestCase):

    def test_recherche_bien(self):
        messages = [
            "Je cherche un F3 à Mermoz",
            "Je voudrais connaître les logements disponibles à Dakar",
            "Quels appartements sont disponibles ?",
        ]

        for message in messages:
            with self.subTest(message=message):
                self.assertEqual(
                    classifier_intention(message),
                    "SEARCH_PROPERTY"
                )

    def test_details_bien(self):
        messages = [
            "Donne-moi les détails du bien numéro 1",
            "Est-ce que le bien numéro 5 possède un parking ?",
        ]

        for message in messages:
            with self.subTest(message=message):
                self.assertEqual(
                    classifier_intention(message),
                    "GET_PROPERTY_DETAILS"
                )

    def test_demande_visite(self):
        messages = [
            "Je souhaite visiter demain",
            "Je veux prendre rendez-vous pour visiter l'appartement",
        ]

        for message in messages:
            with self.subTest(message=message):
                self.assertEqual(
                    classifier_intention(message),
                    "REQUEST_VISIT"
                )

    def test_autre_message(self):
        messages = [
            "Bonjour, comment allez-vous ?",
            "Merci beaucoup",
        ]

        for message in messages:
            with self.subTest(message=message):
                self.assertEqual(
                    classifier_intention(message),
                    "OTHER"
                )


if __name__ == "__main__":
    unittest.main(verbosity=2)
