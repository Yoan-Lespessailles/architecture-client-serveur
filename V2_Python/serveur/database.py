from pathlib import Path


def charger_documents():
    """Lire les fichiers .txt de la base documentaire."""
    dossier = Path(__file__).resolve().parents[1] / "database"

    # Signaler un dossier absent plutôt que charger une base vide.
    if not dossier.is_dir():
        raise FileNotFoundError(f"Base documentaire introuvable : {dossier}")

    documents = {}

    # Trier les fichiers pour conserver le même ordre d’affichage.
    for fichier in sorted(dossier.glob("*.txt")):
        if fichier.is_file():
            # Associer le nom du fichier à son contenu.
            documents[fichier.name] = fichier.read_text(encoding="utf-8")

    return documents