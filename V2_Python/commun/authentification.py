import secrets
import struct
from pathlib import Path

from V2_Python.commun.transfert import recevoir_exactement

CHEMIN_JETON = (
    Path(__file__).resolve().parents[1] / "secrets" / "jeton.txt"
)

TAILLE_MAX_JETON = 256


def charger_jeton():
    """Lire le jeton local sans l’afficher."""
    jeton = CHEMIN_JETON.read_bytes().strip()

    if not jeton or len(jeton) > TAILLE_MAX_JETON:
        raise ValueError("Le fichier du jeton est vide ou trop volumineux.")

    return jeton


def demander_acces(connexion, jeton):
    """Côté client : présenter le jeton et attendre l’autorisation."""
    if not jeton or len(jeton) > TAILLE_MAX_JETON:
        raise ValueError("Taille du jeton incorrecte.")

    connexion.sendall(struct.pack("!I", len(jeton)))
    connexion.sendall(jeton)

    reponse = recevoir_exactement(connexion, 2)

    if reponse != b"OK":
        raise PermissionError("Accès refusé : jeton non accepté.")


def verifier_acces(connexion, jeton_attendu):
    """Côté serveur : contrôler le jeton avant de recevoir le document."""
    entete = recevoir_exactement(connexion, 4)
    taille = struct.unpack("!I", entete)[0]

    if taille == 0 or taille > TAILLE_MAX_JETON:
        connexion.sendall(b"NO")
        return False

    jeton_recu = recevoir_exactement(connexion, taille)

    # Comparaison conçue pour réduire les informations
    # déduites du temps de comparaison.
    accepte = secrets.compare_digest(jeton_recu, jeton_attendu)

    connexion.sendall(b"OK" if accepte else b"NO")

    return accepte