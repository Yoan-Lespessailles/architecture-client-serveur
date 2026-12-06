import argparse
import csv
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from threading import Barrier


def entier_positif(valeur):
    """Vérifier que l'argument est un entier strictement positif."""
    nombre = int(valeur)

    if nombre <= 0:
        raise argparse.ArgumentTypeError("La valeur doit être supérieure à 0.")

    return nombre


def lancer_client(dossier_client, barriere):
    """Lancer un client et mesurer son temps de réponse."""

    # Tous les travailleurs attendent ici avant de lancer les clients.
    barriere.wait()
    debut = time.perf_counter()

    try:
        execution = subprocess.run(
            ["./client"],
            cwd=dossier_client,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=120,
        )

        # Le client doit finir normalement et afficher la confirmation.
        succes = (
            execution.returncode == 0
            and "Le serveur a reçu le document" in execution.stdout
        )

        if succes:
            erreur = ""
        else:
            erreur = (
                f"Code de sortie {execution.returncode}\n"
                f"{execution.stderr}\n{execution.stdout}"
            ).strip()

    except subprocess.TimeoutExpired:
        succes = False
        erreur = "Délai maximal de 120 secondes dépassé."

    except OSError as exception:
        succes = False
        erreur = str(exception)

    duree = time.perf_counter() - debut
    return succes, duree, erreur


def main():
    # Lire les paramètres donnés dans la commande.
    arguments = argparse.ArgumentParser(
        description="Mesurer les performances du serveur TCP."
    )

    arguments.add_argument(
        "architecture",
        choices=("sequentiel", "multithread"),
        help="Version du serveur actuellement lancée.",
    )

    arguments.add_argument(
        "backlog",
        type=entier_positif,
        help="Valeur de listen() utilisée dans le serveur.",
    )

    arguments.add_argument(
        "--clients",
        type=entier_positif,
        nargs="+",
        default=[1, 2, 5, 10, 20],
        help="Nombres de clients à tester. Par défaut : 1 2 5 10 20.",
    )

    arguments.add_argument(
        "--repetitions",
        type=entier_positif,
        default=3,
        help="Nombre de répétitions par charge. Par défaut : 3.",
    )

    parametres = arguments.parse_args()

    racine = Path(__file__).resolve().parent
    dossier_client = racine / "client"

    if not (dossier_client / "client").is_file():
        arguments.error(
            f"Exécutable introuvable : {dossier_client / 'client'}. "
            "Compile d'abord le client."
        )

    # Préparer un dossier commun aux différentes campagnes.
    dossier_resultats = racine / "resultats"
    dossier_resultats.mkdir(exist_ok=True)

    # Chaque campagne possède un identifiant unique basé sur la date.
    campagne = datetime.now().astimezone().strftime("%Y%m%d_%H%M%S_%f%z")
    nom_campagne = (
        f"{campagne}_{parametres.architecture}"
        f"_backlog-{parametres.backlog}"
    )

    fichier_resultats = dossier_resultats / f"{nom_campagne}.csv"
    fichier_erreurs = dossier_resultats / f"{nom_campagne}_erreurs.log"

    print(f"Résultats : {fichier_resultats}")
    print(f"Journal des erreurs : {fichier_erreurs}")
    print(
        "Vérifie que le serveur lancé correspond à l'architecture "
        "et au backlog indiqués."
    )

    # "x" crée des fichiers neufs et empêche un écrasement accidentel.
    with (
        fichier_resultats.open("x", newline="", encoding="utf-8") as fichier,
        fichier_erreurs.open("x", encoding="utf-8") as journal,
    ):
        tableau = csv.writer(fichier)

        tableau.writerow([
            "campagne",
            "architecture",
            "backlog",
            "clients",
            "repetition",
            "succes",
            "echecs",
            "temps_total_s",
            "temps_moyen_reponse_s",
            "debit_req_s",
        ])

        for nombre_clients in parametres.clients:
            for repetition in range(1, parametres.repetitions + 1):
                # Un participant par client, plus le programme principal.
                barriere = Barrier(nombre_clients + 1)

                with ThreadPoolExecutor(
                    max_workers=nombre_clients
                ) as executant:
                    taches = [
                        executant.submit(
                            lancer_client,
                            dossier_client,
                            barriere,
                        )
                        for _ in range(nombre_clients)
                    ]

                    # Déclencher le chronomètre avant de libérer les clients.
                    debut_lot = time.perf_counter()
                    barriere.wait()

                    # Attendre la fin de tous les clients.
                    resultats = [tache.result() for tache in taches]
                    temps_total = time.perf_counter() - debut_lot

                # Calculer la moyenne sur les clients ayant réussi.
                durees_reussies = [
                    duree
                    for succes, duree, erreur in resultats
                    if succes
                ]

                nombre_succes = len(durees_reussies)
                nombre_echecs = nombre_clients - nombre_succes

                if nombre_succes > 0:
                    temps_moyen = sum(durees_reussies) / nombre_succes
                    moyenne_affichee = f"{temps_moyen:.4f} s"
                else:
                    # Une case vide indique qu'aucune réponse n'a réussi.
                    temps_moyen = ""
                    moyenne_affichee = "indisponible"

                debit = nombre_succes / temps_total

                tableau.writerow([
                    campagne,
                    parametres.architecture,
                    parametres.backlog,
                    nombre_clients,
                    repetition,
                    nombre_succes,
                    nombre_echecs,
                    temps_total,
                    temps_moyen,
                    debit,
                ])
                fichier.flush()

                # Afficher les erreurs après le chronométrage.
                # Leur affichage ne ralentit donc pas le lot mesuré.
                for numero_client, resultat in enumerate(resultats, start=1):
                    succes, duree, erreur = resultat

                    if not succes:
                        message = (
                            f"{nombre_clients} clients | "
                            f"essai {repetition} | "
                            f"client {numero_client}\n{erreur}\n"
                        )
                        print(f"Échec client : {message}")
                        journal.write(message + "\n")

                journal.flush()

                print(
                    f"{parametres.architecture} | "
                    f"{nombre_clients} clients | "
                    f"essai {repetition} | "
                    f"{nombre_succes}/{nombre_clients} réussites | "
                    f"total {temps_total:.4f} s | "
                    f"réponse moyenne {moyenne_affichee} | "
                    f"{debit:.2f} requêtes/s"
                )


if __name__ == "__main__":
    main()