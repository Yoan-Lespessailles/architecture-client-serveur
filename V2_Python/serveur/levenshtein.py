def formater_texte(texte):
    """Mettre en minuscules et réduire les espaces successifs."""
    return " ".join(texte.lower().split())


def calculer_distance(texte, reference):
    """Calculer la distance entre deux textes déjà formatés."""
    longueur_reference = len(reference)

    # Transformer un texte vide en chaque début de la référence :
    # il faut 0, 1, 2... insertions.
    ligne_precedente = list(range(longueur_reference + 1))

    for indice_texte, caractere_texte in enumerate(texte, start=1):
        # Transformer ce début du texte en chaîne vide
        # demande indice_texte suppressions.
        ligne_en_cours = [indice_texte]

        for indice_reference, caractere_reference in enumerate(
            reference, start=1
        ):
            suppression = ligne_precedente[indice_reference] + 1
            insertion = ligne_en_cours[indice_reference - 1] + 1

            # Garder le caractère coûte 0, le remplacer coûte 1.
            cout = 0 if caractere_texte == caractere_reference else 1
            remplacement = ligne_precedente[indice_reference - 1] + cout

            ligne_en_cours.append(
                min(suppression, insertion, remplacement)
            )

        # La ligne terminée sert au calcul de la suivante.
        ligne_precedente = ligne_en_cours

    return ligne_precedente[-1]


def comparer_textes(texte, reference):
    """Retourner la distance et le pourcentage de similarité."""
    texte_formate = formater_texte(texte)
    reference_formatee = formater_texte(reference)

    distance = calculer_distance(texte_formate, reference_formatee)
    longueur_max = max(len(texte_formate), len(reference_formatee))

    # Deux textes vides sont identiques.
    if longueur_max == 0:
        similarite = 100.0
    else:
        similarite = 100 * (1 - distance / longueur_max)

    return distance, similarite