
from agent.intent_classifier import classifier_intention


messages = [
    "Je cherche un F3 à Mermoz",
    "Donne-moi les détails du bien numéro 1",
    "Je souhaite visiter demain",
    "Bonjour, comment allez-vous ?",
    "Je voudrais connaître les logements disponibles à Dakar",
    "Est-ce que le bien numéro 5 possède un parking ?",
    "Je veux prendre rendez-vous pour visiter l'appartement",
]

for message in messages:
    intention = classifier_intention(message)

    print(f"Message : {message}")
    print(f"Intention : {intention}")
    print("-" * 40)
