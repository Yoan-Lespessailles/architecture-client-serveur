import json
import struct

from V2_Python.serveur.correspondances import chercher_correspondances
from V2_Python.serveur.levenshtein import comparer_textes
from V2_Python.serveur.rapport import enregistrer_rapport
from V2_Python.commun.transfert import recevoir_exactement

TAILLE_MAX_DOCUMENT = 64 * 1024


def traiter_client(connexion, adresse_client, documents):
    """Recevoir un document, l’analyser et renvoyer son rapport."""
    # Chaque appel possède sa propre connexion.
    with connexion:
        connexion.settimeout(30)

        try:
            entete = recevoir_exactement(connexion, 4)
            taille = struct.unpack("!I", entete)[0]

            if taille > TAILLE_MAX_DOCUMENT:
                raise ValueError("Le document dépasse 64 Kio.")

            contenu = recevoir_exactement(connexion, taille)
            texte = contenu.decode("utf-8")

            comparaisons = []

            # La base est partagée entre les threads en lecture seule.
            for nom, reference in documents.items():
                distance, similarite = comparer_textes(texte, reference)

                comparaisons.append({
                    "source": nom,
                    "distance": distance,
                    "similarite_pourcent": similarite,
                })

            resultat = chercher_correspondances(texte, documents)

            # Chaque analyse conserve son propre fichier de rapport.
            chemin, rapport = enregistrer_rapport(resultat, comparaisons)

            reponse = json.dumps(
                rapport, ensure_ascii=False
            ).encode("utf-8")

            connexion.sendall(struct.pack("!I", len(reponse)))
            connexion.sendall(reponse)

            taux = resultat["taux"]
            resume = "non calculable" if taux is None else f"{taux:.2f} %"

            print(
                f"Client {adresse_client} : analyse terminée, "
                f"passages communs = {resume}\n"
                f"Rapport : {chemin}"
            )

        except (OSError, ValueError) as erreur:
            # Une erreur sur cette connexion termine son traitement.
            print(f"Erreur avec {adresse_client} : {erreur}")