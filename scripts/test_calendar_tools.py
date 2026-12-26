from datetime import datetime
from integrations.calendar_tools import creer_visite
import unittest
from unittest.mock import patch, MagicMock

from integrations.calendar_tools import (
    proposer_creneaux,
    _convertir_intervalle
)

class FixedDateTime(datetime):

    @classmethod
    def now(cls, tz=None):
        return cls(2026, 12, 26, 8, 0, tzinfo=tz)
class TestCalendarTools(unittest.TestCase):

    @patch("integrations.calendar_tools.get_calendar_service")
    def test_proposer_creneaux_avec_conflit(self, mock_service):

        # Simulation d'un rendez-vous Google Calendar
        evenement = {
            "id": "event-1",
            "status": "confirmed",
            "start": {
                "dateTime": "2027-01-04T10:00:00+00:00"
            },
            "end": {
                "dateTime": "2027-01-04T11:00:00+00:00"
            }
        }

        service = MagicMock()
        mock_service.return_value = service

        service.events.return_value.list.return_value.execute.return_value = {
            "items": [evenement]
        }

        resultat = proposer_creneaux("2027-01-04")

        self.assertTrue(resultat["success"])
        self.assertEqual(resultat["duration_minutes"], 45)

        horaires = [
            slot["start"][11:16]
            for slot in resultat["available_slots"]
        ]

        # Le créneau 09h00 est libre.
        self.assertIn("09:00", horaires)

        # Les créneaux qui chevauchent le rendez-vous sont exclus.
        self.assertNotIn("09:45", horaires)
        self.assertNotIn("10:30", horaires)

        print("\nTest conflit : réussi")

    def test_refuser_le_dimanche(self):

        resultat = proposer_creneaux("2027-01-03")

        self.assertFalse(resultat["success"])
        self.assertIn("dimanche", resultat["error"])

        print("\nTest dimanche : réussi")

    def test_refuser_date_invalide(self):

        resultat = proposer_creneaux("mauvaise-date")

        self.assertFalse(resultat["success"])
        self.assertIn("Date invalide", resultat["error"])

        print("\nTest date invalide : réussi")

    def test_convertir_evenement_journee_entiere(self):

        evenement = {
            "start": {"date": "2027-01-04"},
            "end": {"date": "2027-01-05"}
        }

        debut, fin = _convertir_intervalle(evenement)

        self.assertEqual(debut.hour, 0)
        self.assertEqual(fin.hour, 0)
        self.assertEqual((fin - debut).days, 1)

        print("\nTest événement journée entière : réussi")


    def test_refuser_creation_sans_confirmation(self):

        resultat = creer_visite(
            date_visite="2027-01-04",
            heure_debut="10:00",
            nom_client="Client Test",
            bien_id=1
        )

        self.assertFalse(resultat["success"])
        self.assertIn("confirmation humaine", resultat["error"])

        print("\nTest refus sans confirmation : réussi")

    def test_refuser_creation_confirmation_absente(self):

        resultat = creer_visite(
            date_visite="2027-01-04",
            heure_debut="10:00",
            nom_client="Client Test",
            bien_id=1,
            confirmation_humaine=False
        )

        self.assertFalse(resultat["success"])
        self.assertIn("confirmation humaine", resultat["error"])

        print("\nTest confirmation fausse : réussi")

    @patch("integrations.calendar_tools.get_calendar_service")
    def test_creer_visite_avec_confirmation(self, mock_service):

        service = MagicMock()
        mock_service.return_value = service

        service.events.return_value.list.return_value.execute.return_value = {
            "items": []
        }

        service.events.return_value.insert.return_value.execute.return_value = {
            "id": "event-test-123",
            "htmlLink": "https://calendar.google.com/event-test-123"
        }

        with patch(
            "integrations.calendar_tools.datetime"
        ) as mock_datetime:

            from datetime import datetime, timezone

            mock_datetime.now.return_value = datetime(
                2026, 12, 26, 8, 0,
                tzinfo=timezone.utc
            )

            mock_datetime.strptime = datetime.strptime

            resultat = creer_visite(
                date_visite="2027-01-04",
                heure_debut="10:00",
                nom_client="Client Test",
                bien_id=1,
                confirmation_humaine=True
            )

        self.assertTrue(resultat["success"])
        self.assertEqual(resultat["event_id"], "event-test-123")

        evenement = service.events.return_value.insert.call_args.kwargs["body"]

        self.assertEqual(
            evenement["summary"],
            "Visite immobilière - Bien #1"
        )

        self.assertEqual(
            evenement["start"]["dateTime"],
            "2027-01-04T10:00:00+00:00"
        )

        self.assertEqual(
            evenement["end"]["dateTime"],
            "2027-01-04T10:45:00+00:00"
        )

        service.events.return_value.insert.assert_called_once()

        print("\nTest création simulée : réussi")

    @patch("integrations.calendar_tools.get_calendar_service")
    def test_refuser_creation_creneau_occupe(self, mock_service):

        evenement = {
            "id": "event-occupied",
            "status": "confirmed",
            "start": {
                "dateTime": "2027-01-04T10:00:00+00:00"
            },
            "end": {
                "dateTime": "2027-01-04T11:00:00+00:00"
            }
        }

        service = MagicMock()
        mock_service.return_value = service

        service.events.return_value.list.return_value.execute.return_value = {
            "items": [evenement]
        }

        with patch(
            "integrations.calendar_tools.datetime"
        ) as mock_datetime:

            from datetime import datetime, timezone

            mock_datetime.now.return_value = datetime(
                2026, 12, 26, 8, 0,
                tzinfo=timezone.utc
            )

            mock_datetime.strptime = datetime.strptime

            resultat = creer_visite(
                date_visite="2027-01-04",
                heure_debut="10:00",
                nom_client="Client Test",
                bien_id=1,
                confirmation_humaine=True
            )

        self.assertFalse(resultat["success"])
        self.assertIn("n'est plus disponible", resultat["error"])

        service.events.return_value.insert.assert_not_called()

        print("\nTest refus créneau occupé : réussi")

if __name__ == "__main__":
    unittest.main(verbosity=2)
