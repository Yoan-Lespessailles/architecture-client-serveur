import json
import socket
import struct
from pathlib import Path

from V2_Python.commun.transfert import recevoir_exactement

ADRESSE = "127.0.0.1"
PORT = 7891

DOSSIER = Path(__file__).resolve().parent
DOSSIER_PROJET = DOSSIER.parent

FICHIER = DOSSIER_PROJET / "document_test.txt"

TAILLE_MAX_DOCUMENT = 64 * 1024
TAILLE_MAX_RAPPORT = 4 * 1024 * 1024

try:
    contenu = FICHIER.read_bytes()

    if len(contenu) > TAILLE_MAX_DOCUMENT:
        raise ValueError("Le fichier dépasse la limite de 64 Kio.")

    print(f"Taille du document : {len(contenu)} octets")

    # Le délai couvre chaque opération réseau bloquante.
    with socket.create_connection((ADRESSE, PORT), timeout=30) as client:
        client.sendall(struct.pack("!I", len(contenu)))
        client.sendall(contenu)

        # Recevoir la taille du rapport.
        entete = recevoir_exactement(client, 4)
        taille = struct.unpack("!I", entete)[0]

        if taille > TAILLE_MAX_RAPPORT:
            raise ValueError("Le rapport dépasse la limite de 4 Mio.")

        # Recevoir et décoder tout le rapport.
        reponse = recevoir_exactement(client, taille)
        rapport = json.loads(reponse.decode("utf-8"))

    # Afficher un résumé du résultat.
    passages = rapport["passages_communs"]
    taux = passages["taux"]

    if taux is None:
        print("Taux non calculable : le document ne contient aucun mot.")
    else:
        print(f"Taux de passages communs : {taux:.2f} %")
        print(
            f"{passages['mots_couverts']} mots couverts "
            f"sur {passages['total_mots']} mots."
        )

    # Conserver une copie côté client.
    # Ce fichier est remplacé à chaque analyse.
    chemin = DOSSIER / "dernier_rapport.json"

    with chemin.open("w", encoding="utf-8") as fichier:
        json.dump(rapport, fichier, ensure_ascii=False, indent=4)

    print(f"Rapport reçu et enregistré : {chemin}")

except (OSError, ValueError, KeyError, TypeError) as erreur:
    print(f"Erreur : {erreur}")
    raise SystemExit(1)