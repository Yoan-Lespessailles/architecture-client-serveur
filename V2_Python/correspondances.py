import re


def decouper_phrases(texte):
    """Découper le texte après les points, points d’interrogation et d’exclamation."""
    return [
        phrase.strip()
        for phrase in re.split(r"(?<=[.!?])\s+", texte)
        if phrase.strip()
    ]


def formater_phrase(phrase):
    """Ignorer les majuscules et les espaces superflus."""
    return " ".join(phrase.lower().split())


def chercher_correspondances(texte, documents):
    """Calculer la part des mots appartenant à des phrases communes."""
    # Associer chaque phrase de référence aux fichiers qui la contiennent.
    sources_par_phrase = {}

    for nom, contenu in documents.items():
        for phrase in decouper_phrases(contenu):
            phrase_formatee = formater_phrase(phrase)

            # Un ensemble évite de répéter le même nom de fichier.
            sources_par_phrase.setdefault(phrase_formatee, set()).add(nom)

    total_mots = 0
    mots_couverts = 0
    correspondances = []

    for phrase in decouper_phrases(texte):
        phrase_formatee = formater_phrase(phrase)
        nombre_mots = len(phrase_formatee.split())
        total_mots += nombre_mots

        sources = sources_par_phrase.get(phrase_formatee)

        if sources:
            # Compter cette occurrence une seule fois,
            # même si plusieurs documents contiennent la phrase.
            mots_couverts += nombre_mots

            correspondances.append({
                "phrase": phrase,
                "sources": sorted(sources),
                "nombre_mots": nombre_mots,
            })

    # None signifie que le document ne contient aucun mot.
    taux = None
    if total_mots > 0:
        taux = 100 * mots_couverts / total_mots

    return {
        "taux": taux,
        "total_mots": total_mots,
        "mots_couverts": mots_couverts,
        "correspondances": correspondances,
    }