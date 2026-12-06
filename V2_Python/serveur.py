import socket
import struct
import json

from transfert import recevoir_exactement
from database import charger_documents
from levenshtein import comparer_textes
from correspondances import chercher_correspondances
from rapport import enregistrer_rapport

ADRESSE = "127.0.0.1"
PORT = 7891
TAILLE_MAX = 64 * 1024

# Charger la base une seule fois au démarrage du serveur.
documents = charger_documents()

print(f"Nombre de documents : {len(documents)}")

with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as serveur:
    serveur.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    serveur.bind((ADRESSE, PORT))
    serveur.listen()

    print(f"Serveur en écoute sur {ADRESSE}:{PORT}")

    while True:
        connexion, adresse_client = serveur.accept()

        with connexion:
            # Éviter qu’un client bloque indéfiniment la réception.
            connexion.settimeout(10)

            try:
                # Lire les quatre octets qui indiquent la taille.
                entete = recevoir_exactement(connexion, 4)
                taille = struct.unpack("!I", entete)[0]

                if taille > TAILLE_MAX:
                    raise ValueError("Le document dépasse 64 Kio.")

                # Attendre tout le contenu annoncé.
                contenu = recevoir_exactement(connexion, taille)

                # Interpréter le document comme du texte UTF-8.
                texte = contenu.decode("utf-8")

                                # Conserver les comparaisons globales dans une liste.
                comparaisons = []

                for nom, reference in documents.items():
                    distance, similarite = comparer_textes(texte, reference)

                    comparaisons.append({
                        "source": nom,
                        "distance": distance,
                        "similarite_pourcent": similarite,
                    })

                # Rechercher les phrases communes.
                resultat = chercher_correspondances(texte, documents)

                # Enregistrer les deux types de résultats.
                chemin, rapport = enregistrer_rapport(resultat, comparaisons)

                # Afficher uniquement un résumé.
                if resultat["taux"] is None:
                    print("Analyse terminée : document sans mots.")
                else:
                    print(
                        f"Analyse terminée : {resultat['taux']:.2f} % "
                        f"de passages communs "
                        f"({resultat['mots_couverts']}/"
                        f"{resultat['total_mots']} mots)."
                    )

                print(f"Rapport enregistré : {chemin}")

                # Convertir le rapport en octets UTF-8.
                reponse = json.dumps(
                    rapport, ensure_ascii=False
                ).encode("utf-8")

                # Annoncer la taille, puis envoyer le rapport complet.
                connexion.sendall(struct.pack("!I", len(reponse)))
                connexion.sendall(reponse)


            except (OSError, ValueError) as erreur:
                print(f"Erreur avec {adresse_client} : {erreur}")