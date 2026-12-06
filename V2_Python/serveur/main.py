import socket
import threading

from V2_Python.serveur.database import charger_documents
from V2_Python.serveur.traitement_client import traiter_client

ADRESSE = "127.0.0.1"
PORT = 7891


def main():
    # Charger les documents une seule fois.
    documents = charger_documents()
    print(f"Nombre de documents : {len(documents)}")

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as serveur:
        serveur.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        serveur.bind((ADRESSE, PORT))
        serveur.listen(64)

        print(f"Serveur en écoute sur {ADRESSE}:{PORT}")

        try:
            while True:
                connexion, adresse_client = serveur.accept()

                # Préparer un thread pour cette connexion.
                thread = threading.Thread(
                    target=traiter_client,
                    args=(connexion, adresse_client, documents),
                )

                try:
                    # Démarrer le traitement et revenir à accept().
                    thread.start()
                except RuntimeError as erreur:
                    # Fermer la connexion si le thread ne démarre pas.
                    connexion.close()
                    print(f"Impossible de démarrer le thread : {erreur}")

        except KeyboardInterrupt:
            print("\nArrêt de l’écoute. Les traitements en cours se terminent.")


if __name__ == "__main__":
    main()