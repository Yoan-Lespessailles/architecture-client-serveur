import socket
import struct


def main():
    # Connexion au serveur multithread.
    with socket.create_connection(("127.0.0.1", 7891), timeout=5) as client:
        taille_annoncee = 583
        contenu_partiel = b"Bonjour..."

        # Envoyer la taille sur 4 octets dans l'ordre réseau.
        client.sendall(struct.pack("!I", taille_annoncee))

        # Envoyer seulement 10 octets sur les 583 annoncés.
        client.sendall(contenu_partiel)

        print(
            f"{len(contenu_partiel)} octets envoyés "
            f"sur {taille_annoncee} annoncés."
        )
        print("Dans un autre terminal, lance le client C.")
        input("Après sa réponse, appuie sur Entrée pour déconnecter ce client.")

    # La sortie du bloc 'with' ferme la connexion.
    print("Client incomplet déconnecté. Relance le client C pour vérifier.")


if __name__ == "__main__":
    main()