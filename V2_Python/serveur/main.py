import socket
import threading

from V2_Python.commun.tls import creer_contexte_serveur
from V2_Python.serveur.database import charger_documents
from V2_Python.serveur.traitement_client import traiter_client

ADRESSE = "127.0.0.1"
PORT = 7891


def accueillir_client(connexion, adresse_client, documents, contexte):
    """Établir TLS, puis lancer le traitement du document."""
    with connexion:
        try:
            # Limiter l’attente pendant la négociation TLS.
            connexion.settimeout(10)

            # Cette négociation s’effectue dans le thread du client.
            with contexte.wrap_socket(
                connexion, server_side=True
            ) as connexion_tls:
                print(
                    f"Client {adresse_client} : "
                    f"connexion {connexion_tls.version()}"
                )

                # Le traitement existant utilise désormais la socket TLS.
                traiter_client(connexion_tls, adresse_client, documents)

        except OSError as erreur:
            print(f"Erreur de connexion avec {adresse_client} : {erreur}")


def main():
    documents = charger_documents()
    contexte = creer_contexte_serveur()

    print(f"Nombre de documents : {len(documents)}")

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as serveur:
        serveur.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        serveur.bind((ADRESSE, PORT))
        serveur.listen(64)

        print(f"Serveur TLS en écoute sur {ADRESSE}:{PORT}")

        try:
            while True:
                connexion, adresse_client = serveur.accept()

                thread = threading.Thread(
                    target=accueillir_client,
                    args=(
                        connexion,
                        adresse_client,
                        documents,
                        contexte,
                    ),
                )

                try:
                    thread.start()
                except RuntimeError as erreur:
                    connexion.close()
                    print(f"Impossible de démarrer le thread : {erreur}")

        except KeyboardInterrupt:
            print(
                "\nArrêt de l’écoute. "
                "Les traitements en cours se terminent."
            )


if __name__ == "__main__":
    main()