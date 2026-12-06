import os
import secrets
from pathlib import Path


def main():
    dossier = Path(__file__).resolve().parent / "secrets"
    dossier.mkdir(exist_ok=True, mode=0o700)

    chemin = dossier / "jeton.txt"

    # Générer un jeton à partir de 32 octets aléatoires.
    jeton = secrets.token_urlsafe(32)

    try:
        # Créer le fichier sans écraser un jeton existant.
        # 0o600 autorise uniquement le propriétaire à le lire et l’écrire.
        descripteur = os.open(
            chemin,
            os.O_WRONLY | os.O_CREAT | os.O_EXCL,
            0o600,
        )
    except FileExistsError:
        print("Un jeton existe déjà. Il a été conservé.")
        return

    with os.fdopen(descripteur, "w", encoding="ascii") as fichier:
        fichier.write(jeton)

    # Afficher le chemin, sans révéler le secret.
    print(f"Jeton créé dans : {chemin}")


if __name__ == "__main__":
    main()