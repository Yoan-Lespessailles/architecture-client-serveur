import hashlib
from pathlib import Path

import pydenticon


def enregistrer_identicon(certificat, nom_fichier="identicon_serveur.png"):
    """Générer une image à partir du certificat reçu par TLS."""
    # Calculer l’empreinte SHA-256 du certificat.
    empreinte = hashlib.sha256(certificat).hexdigest()

    # Préparer une grille de 5 cases sur 5.
    generateur = pydenticon.Generator(
        5,
        5,
        foreground=[
            "#2563eb",
            "#059669",
            "#9333ea",
            "#dc2626",
        ],
        background="#ffffff",
    )

    # La bibliothèque transforme l’empreinte en image.
    image = generateur.generate(
        empreinte,
        250,
        250,
        output_format="png",
    )

    chemin = Path(__file__).resolve().parent / nom_fichier
    chemin.write_bytes(image)

    return chemin, empreinte