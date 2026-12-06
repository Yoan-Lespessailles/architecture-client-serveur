import ssl
from pathlib import Path

DOSSIER_CERTIFICATS = (
    Path(__file__).resolve().parents[1] / "certificats"
)


def creer_contexte_serveur():
    """Charger le certificat et la clé privée du serveur."""
    contexte = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    contexte.minimum_version = ssl.TLSVersion.TLSv1_2

    contexte.load_cert_chain(
        certfile=str(DOSSIER_CERTIFICATS / "serveur.crt"),
        keyfile=str(DOSSIER_CERTIFICATS / "serveur.key"),
    )

    return contexte


def creer_contexte_client():
    """Faire confiance au certificat préparé pour ce serveur local."""
    contexte = ssl.create_default_context(
        cafile=str(DOSSIER_CERTIFICATS / "serveur.crt")
    )
    contexte.minimum_version = ssl.TLSVersion.TLSv1_2

    return contexte