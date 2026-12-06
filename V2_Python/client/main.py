import json
import socket
import ssl
import struct
from pathlib import Path

from V2_Python.commun.tls import creer_contexte_client
from V2_Python.commun.transfert import recevoir_exactement
from V2_Python.client.identicon import enregistrer_identicon
from V2_Python.commun.authentification import (
    charger_jeton,
    demander_acces,
)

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

    contexte = creer_contexte_client()

    print(f"Taille du document : {len(contenu)} octets")

    jeton = charger_jeton()

    with socket.create_connection(
        (ADRESSE, PORT), timeout=30
    ) as connexion:
        # Vérifier le certificat et son identité avant tout envoi.
        with contexte.wrap_socket(
            connexion, server_hostname="localhost"
        ) as client:
            print(f"Connexion sécurisée : {client.version()}")
            print("Certificat du serveur vérifié.")

            # Récupérer le certificat présenté sur cette connexion,
            # après sa vérification par TLS.
            certificat = client.getpeercert(binary_form=True)

            chemin_identicon, empreinte = enregistrer_identicon(certificat)

            print(f"Empreinte SHA-256 : {empreinte}")
            print(f"Identicon enregistré : {chemin_identicon}")

            # 1. Présenter le jeton et attendre l’autorisation.
            demander_acces(client, jeton)
            print("Accès autorisé par le serveur.")

            # 2. Envoyer le document une seule fois.
            client.sendall(struct.pack("!I", len(contenu)))
            client.sendall(contenu)

            # 3. Recevoir la taille du rapport.
            entete = recevoir_exactement(client, 4)
            taille = struct.unpack("!I", entete)[0]

            if taille > TAILLE_MAX_RAPPORT:
                raise ValueError("Le rapport dépasse la limite de 4 Mio.")

            # 4. Recevoir le rapport complet.
            reponse = recevoir_exactement(client, taille)
            rapport = json.loads(reponse.decode("utf-8"))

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

    chemin = DOSSIER / "dernier_rapport.json"

    with chemin.open("w", encoding="utf-8") as fichier:
        json.dump(rapport, fichier, ensure_ascii=False, indent=4)

    print(f"Rapport reçu et enregistré : {chemin}")

except ssl.SSLCertVerificationError as erreur:
    print(f"Certificat du serveur refusé : {erreur}")
    raise SystemExit(1)

except (OSError, ValueError, KeyError, TypeError) as erreur:
    print(f"Erreur : {erreur}")
    raise SystemExit(1)