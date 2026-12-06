import json
from datetime import datetime
from pathlib import Path
from uuid import uuid4


def enregistrer_rapport(resultat, comparaisons):
    """Enregistrer les résultats d’une analyse dans un fichier JSON."""
    dossier = Path(__file__).resolve().parents[1] / "resultats"
    dossier.mkdir(exist_ok=True)

    date = datetime.now().astimezone()

    rapport = {
        "date_analyse": date.isoformat(),
        "passages_communs": resultat,
        "comparaisons_globales": comparaisons,
    }

    # Un nom distinct pour chaque analyse.
    nom = (
        f"analyse_{date.strftime('%Y%m%d_%H%M%S_%f')}"
        f"_{uuid4().hex[:8]}.json"
    )
    chemin = dossier / nom

    with chemin.open("x", encoding="utf-8") as fichier:
        json.dump(rapport, fichier, ensure_ascii=False, indent=4)

    return chemin, rapport