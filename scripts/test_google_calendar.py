
from datetime import datetime, timezone

from integrations.google_calendar import get_calendar_service


def main():
    print("Connexion à Google Calendar...")

    service = get_calendar_service()

    print("Authentification réussie.")

    events = service.events().list(
        calendarId="primary",
        timeMin=datetime.now(timezone.utc).isoformat(),
        maxResults=5,
        singleEvents=True,
        orderBy="startTime"
    ).execute()

    items = events.get("items", [])

    print("Accès au calendrier confirmé.")
    print(f"Nombre d'événements récupérés : {len(items)}")
    print("Test terminé avec succès.")


if __name__ == "__main__":
    main()
