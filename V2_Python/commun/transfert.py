def recevoir_exactement(connexion, taille):
    """Recevoir exactement le nombre d’octets demandé."""
    donnees = bytearray()

    while len(donnees) < taille:
        # Demander uniquement les octets qui manquent.
        morceau = connexion.recv(taille - len(donnees))

        # recv() renvoie des octets vides quand l’autre côté ferme.
        if not morceau:
            raise ConnectionError(
                f"Connexion fermée après {len(donnees)} octets "
                f"sur {taille} attendus."
            )

        donnees.extend(morceau)

    return bytes(donnees)