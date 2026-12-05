import csv
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier

# Indiquer la version du serveur en argument du script.
if len(sys.argv) != 2 or sys.argv[1] not in ("sequentiel", "multithread"):
    sys.exit("Utilisation : python3 test_performances.py multithread")

architecture = sys.argv[1]
racine = Path(__file__).resolve().parent
dossier_client = racine / "client"
fichier_resultats = racine / "resultats_performances.csv"


def lancer_client(barriere):
    # Attendre que tous les clients soient prêts avant de les lancer.
    barriere.wait()
    debut = time.perf_counter()

    try:
        execution = subprocess.run(
            ["./client"],
            cwd=dossier_client,
            capture_output=True,
            text=True,
            timeout=120,
        )

        succes = (
            execution.returncode == 0
            and "Le serveur a reçu le document" in execution.stdout
        )

        if not succes:
            print("Échec client :", execution.stderr or execution.stdout)

    except (subprocess.TimeoutExpired, OSError) as erreur:
        print("Échec client :", erreur)
        succes = False

    duree = time.perf_counter() - debut
    return succes, duree


# Écrire l'en-tête uniquement si le fichier est nouveau ou vide.
ecrire_entete = (
    not fichier_resultats.exists() or fichier_resultats.stat().st_size == 0
)

with fichier_resultats.open("a", newline="", encoding="utf-8") as fichier:
    tableau = csv.writer(fichier)

    if ecrire_entete:
        tableau.writerow([
            "architecture", "clients", "repetition", "succes",
            "temps_total_s", "temps_moyen_reponse_s", "debit_req_s"
        ])

    for nombre_clients in (20,):
        for repetition in range(1, 4):
            # Un participant par client, plus le script principal.
            barriere = Barrier(nombre_clients + 1)

            with ThreadPoolExecutor(max_workers=nombre_clients) as executant:
                taches = [
                    executant.submit(lancer_client, barriere)
                    for _ in range(nombre_clients)
                ]

                debut = time.perf_counter()
                barriere.wait()  # Libérer les clients ensemble.
                resultats = [tache.result() for tache in taches]
                temps_total = time.perf_counter() - debut

            durees_reussies = [
                duree for succes, duree in resultats if succes
            ]
            nombre_succes = len(durees_reussies)

            # Moyenne calculée uniquement sur les réponses réussies.
            temps_moyen = (
                sum(durees_reussies) / nombre_succes
                if nombre_succes else ""
            )
            debit = nombre_succes / temps_total

            tableau.writerow([
                architecture, nombre_clients, repetition, nombre_succes,
                temps_total, temps_moyen, debit
            ])
            fichier.flush()

            print(
                f"{architecture} | {nombre_clients} clients | "
                f"essai {repetition} | {nombre_succes} réussites | "
                f"{temps_total:.4f} s | {debit:.2f} requêtes/s"
            )