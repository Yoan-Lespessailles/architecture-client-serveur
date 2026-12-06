import ssl
from pathlib import Path

from V2_Python.client.identicon import enregistrer_identicon

DOSSIER_PROJET = Path(__file__).resolve().parents[1]
CHEMIN_CERTIFICAT = DOSSIER_PROJET / "certificats" / "serveur.crt"

# Lire le vrai certificat et obtenir ses octets au format DER,
# comme avec getpeercert(binary_form=True).
certificat_pem = CHEMIN_CERTIFICAT.read_text(encoding="ascii")
certificat = ssl.PEM_cert_to_DER_cert(certificat_pem)

# Générer l’image de référence.
chemin_reference, empreinte_reference = enregistrer_identicon(
    certificat,
    "identicon_reference.png",
)

# Modifier artificiellement les données pour tester le générateur.
# Ces octets modifiés ne représentent pas un certificat TLS valide.
donnees_modifiees = certificat + b"simulation"

chemin_modifie, empreinte_modifiee = enregistrer_identicon(
    donnees_modifiees,
    "identicon_simulation.png",
)

print(f"Référence : {chemin_reference}")
print(f"Simulation : {chemin_modifie}")

print(
    "Empreintes différentes :",
    empreinte_reference != empreinte_modifiee,
)

print(
    "Images différentes :",
    chemin_reference.read_bytes() != chemin_modifie.read_bytes(),
)