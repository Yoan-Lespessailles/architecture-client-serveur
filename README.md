# Architecture client-serveur

J’ai développé une application qui compare un document texte à une base documentaire locale. Le dépôt conserve une première version en C et une seconde en Python, avec retour des résultats au client, connexion TLS et authentification par jeton.

L’application fournit deux indicateurs : une similarité globale calculée avec la distance de Levenshtein, et, dans la V2, un taux de mots appartenant à des phrases retrouvées dans la base. Ces résultats aident à examiner les correspondances ; ils ne prouvent pas un plagiat.

## Les deux versions

| Version | Communication et résultats | Accès |
| --- | --- | --- |
| [V1_C](V1_C/) | TCP, un thread par connexion, comparaison globale de Levenshtein. Le serveur affiche les scores et renvoie `OK` au client. | Sans TLS ni authentification. |
| [V2_Python](V2_Python/) | TCP avec TLS, un thread par connexion, Levenshtein et recherche de phrases communes. Le client reçoit un rapport JSON. | Certificat du serveur vérifié, identicon et jeton partagé. |

Les deux serveurs écoutent sur **127.0.0.1:7891**. Lancer une seule version à la fois. Les clients C et Python utilisent des protocoles différents et doivent être associés au serveur de leur version.

## Organisation du dépôt

| Emplacement | Rôle |
| --- | --- |
| `V1_C/client/` | Client C et document de test. |
| `V1_C/serveur/` | Serveur C, chargement des références et Levenshtein. |
| `V1_C/commun/` | Fonctions de transfert partagées. |
| `V1_C/tests/` et `V1_C/test_performances.py` | Tests et mesures de la V1. |
| `V1_C/resultats/` | CSV et journaux des campagnes enregistrées. |
| `V2_Python/client/` | Client Python, identicon et copie du dernier rapport. |
| `V2_Python/serveur/` | Analyse des documents et production des rapports. |
| `V2_Python/commun/` | Transfert, TLS et authentification. |
| `V2_Python/database/` | Références `programmation.txt`, `reseaux.txt` et `securite.txt`. |
| `V2_Python/certificats/` | Certificat public et clé privée locale. |
| `V2_Python/secrets/` | Jeton local, généré après installation et ignoré par Git. |
| `V2_Python/resultats/` | Rapports JSON créés par le serveur. |
| `V2_Python/tests/` | Scripts de test Python. |

Les dossiers de secrets et de résultats Python sont créés au besoin. Ils ne sont pas fournis dans le dépôt.

## Démarrer la V2 Python

Les commandes suivantes sont prévues pour Linux, depuis la racine du dépôt. La version développée et testée utilise Python 3.12. Il faut Python avec le module `venv`, pip et OpenSSL 3.

### 1. Installer les dépendances

~~~bash
git clone https://github.com/Yoan-Lespessailles/architecture-client-serveur.git
cd architecture-client-serveur

python3 -m venv V2_Python/.venv
source V2_Python/.venv/bin/activate
python -m pip install -r V2_Python/requirements.txt
~~~

Le fichier [requirements.txt](V2_Python/requirements.txt) déclare `pydenticon==0.3.1`, utilisé pour les images. Les échanges TLS utilisent le module `ssl` de Python.

### 2. Préparer le certificat local

La clé privée est exclue de Git. Le certificat public livré dans le dépôt ne permet donc pas, seul, de démarrer le serveur après un nouveau clonage.

Pour une nouvelle installation locale, générer une paire clé/certificat. Cette commande remplace le certificat de démonstration fourni. Sur une installation déjà configurée, conserver la paire existante et passer à l’étape suivante.

~~~bash
mkdir -p V2_Python/certificats

openssl req -x509 -newkey rsa:3072 -sha256 -noenc \
  -keyout V2_Python/certificats/serveur.key \
  -out V2_Python/certificats/serveur.crt \
  -days 365 \
  -subj "/CN=localhost" \
  -addext "subjectAltName=DNS:localhost,IP:127.0.0.1" \
  -addext "basicConstraints=critical,CA:FALSE" \
  -addext "keyUsage=critical,digitalSignature,keyEncipherment" \
  -addext "extendedKeyUsage=serverAuth"

chmod 600 V2_Python/certificats/serveur.key
~~~

Vérifier les identités et la période de validité :

~~~bash
openssl x509 -in V2_Python/certificats/serveur.crt \
  -noout -subject -dates -ext subjectAltName
~~~

Le serveur utilise la clé et le certificat. Le client utilise uniquement le certificat public comme référence de confiance et vérifie le nom `localhost`.

Pour un essai sur deux machines, il faut adapter les adresses et l’identité du certificat, transmettre une copie fiable du certificat public au client et conserver la clé privée uniquement côté serveur. Les paramètres actuels visent un essai sur une seule machine.

### 3. Générer le jeton

~~~bash
python -m V2_Python.generer_jeton
~~~

Le script crée `V2_Python/secrets/jeton.txt` avec les permissions `0o600`. Il conserve un jeton déjà présent et n’affiche pas le secret.

Pour l’essai local, client et serveur lisent le même fichier. Sur deux machines, les deux installations doivent disposer du même jeton, transmis par un moyen fiable.

### 4. Lancer le serveur

~~~bash
source V2_Python/.venv/bin/activate
python -m V2_Python.serveur.main
~~~

Le serveur charge les trois références, puis attend les connexions.

### 5. Lancer le client

Dans un second terminal, depuis la racine du dépôt :

~~~bash
source V2_Python/.venv/bin/activate
python -m V2_Python.client.main
~~~

Le client envoie [document_test.txt](V2_Python/document_test.txt). Pour analyser un autre document, remplacer son contenu par un texte UTF-8 ou modifier la constante `FICHIER` dans [client/main.py](V2_Python/client/main.py).

Pour le document fourni, le résultat attendu est :

~~~text
Accès autorisé par le serveur.
Taux de passages communs : 61.63 %
53 mots couverts sur 86 mots.
~~~

Le rapport comporte quatre phrases communes et les trois comparaisons globales. La version TLS affichée dépend de la négociation ; les essais réalisés ont utilisé TLS 1.3.

## Résultats produits

| Fichier | Contenu et conservation |
| --- | --- |
| `V2_Python/resultats/analyse_*.json` | Un rapport par analyse, avec date et identifiant dans le nom. |
| `V2_Python/client/dernier_rapport.json` | Rapport reçu par le client, remplacé à chaque analyse. |
| `V2_Python/client/identicon_serveur.png` | Image du certificat présenté sur la connexion après sa vérification TLS. |

Chaque rapport contient `date_analyse`, `passages_communs` et `comparaisons_globales`. Les correspondances indiquent la phrase, ses sources et son nombre de mots. Les comparaisons globales indiquent la distance et la similarité pour chaque référence.

Les rapports et les images générées sont ignorés par Git.

## Comprendre les scores

### Similarité globale

La distance de Levenshtein compte le nombre minimal d’insertions, de suppressions et de remplacements pour transformer un texte en l’autre.

~~~text
similarité (%) = 100 × (1 − distance / longueur du texte le plus long)
~~~

Les textes sont comparés après mise en minuscules et réduction des espaces successifs. Deux textes vides reçoivent une similarité de 100 %. La V1 compte des octets, la V2 des points de code Unicode : leurs scores peuvent différer.

### Taux de passages communs

La V2 découpe le document en phrases et recherche des phrases entières identiques après mise en forme. Elle conserve les accents et la ponctuation. Un mot correspond ici à un élément séparé par des espaces après normalisation.

~~~text
taux (%) = 100 × mots couverts par les correspondances / mots du document envoyé
~~~

Chaque occurrence de phrase du document envoyé est comptée une seule fois, même si plusieurs références la contiennent. Si cette phrase apparaît à deux endroits du document envoyé, les deux occurrences contribuent au total.

Dans le document fourni, les quatre phrases retrouvées comptent 14, 17, 11 et 11 mots : 53 mots sur 86 donnent 61,63 %. Pour un document sans mots, le taux est non calculable et apparaît comme `null` dans le JSON.

Un taux de 0 % signifie qu’aucune correspondance n’a été détectée par cette méthode dans cette base. La recherche ne couvre ni les sources extérieures ni les reformulations. Une citation correctement attribuée peut aussi produire une correspondance.

## Sécurité et protocole de la V2

Le client établit TLS et vérifie le certificat avant de présenter le jeton. Le serveur répond `OK` ou `NO` et accepte le document seulement après autorisation. Le jeton, le document et le rapport transitent dans la connexion TLS.

Les longueurs sont encodées sur quatre octets dans l’ordre réseau. La taille maximale du document est de 64 Kio ; celle du jeton est de 256 octets. Le client refuse un rapport annoncé de plus de 4 Mio.

Le client calcule une empreinte SHA-256 du certificat vérifié et la fournit à `pydenticon`. L’image sert de repère visuel. La validation TLS assure la vérification du serveur.

Cette version utilise un certificat autosigné explicitement approuvé et un jeton partagé. Elle ne propose ni comptes individuels ni expiration automatique du jeton. Le nombre de threads n’est pas limité et les opérations réseau ont des délais d’attente, sans délai global imposé aux calculs.

## Tests de la V2

### Test visuel de l’identicon

Depuis la racine, avec le venv activé :

~~~bash
python -m V2_Python.tests.test_identicon
~~~

Ce test fonctionne sans serveur. Il génère une image de référence depuis le certificat local, puis une seconde depuis les mêmes octets auxquels il ajoute une donnée de simulation. Il compare les empreintes et les fichiers PNG.

Les images se trouvent dans `V2_Python/client/identicon_reference.png` et `identicon_simulation.png`. Les données modifiées ne sont pas un certificat TLS valide : ce test examine le générateur d’images, pas une connexion à un faux serveur.

### Vérifications manuelles de l’accès

| Scénario | Manipulation temporaire dans le client | Résultat attendu |
| --- | --- | --- |
| Mauvais nom de serveur | Remplacer `server_hostname="localhost"` par `server_hostname="faux-serveur"`. | Certificat refusé avant l’envoi du document. |
| Mauvais jeton | Remplacer `jeton = charger_jeton()` par `jeton = b"jeton-invalide-pour-le-test"`. | TLS réussit, puis l’accès est refusé sans analyse du document. |

Rétablir les valeurs normales après chaque test. Ces deux scénarios ont été vérifiés pendant le développement.

### Ancien test de déconnexion

[V2_Python/tests/test_deconnexion.py](V2_Python/tests/test_deconnexion.py) correspond à l’étape antérieure à TLS et au jeton. Il ouvre une connexion TCP simple et doit être adapté avant de vérifier une réception incomplète sur le serveur actuel. Il ne faut pas interpréter son échec de négociation comme un échec de l’analyse des documents.

## Compiler et lancer la V1 C

Il faut GCC, les en-têtes POSIX et pthreads, ainsi que Python 3 pour les scripts de test.

Depuis la racine du dépôt, compiler le serveur :

~~~bash
cd V1_C/serveur
gcc -Wall -Wextra -pthread -I../commun \
  serveur.c database.c levenshtein.c ../commun/transfert.c -o serveur
./serveur
~~~

Dans un second terminal, depuis la racine :

~~~bash
cd V1_C/client
gcc -Wall -Wextra -I../commun \
  client.c fichier.c ../commun/transfert.c -o client
./client
~~~

Les dossiers de lancement comptent : le serveur charge `database/` et le client lit `document_test.txt` avec des chemins relatifs. La V1 affiche les similarités côté serveur et confirme la réception côté client.

La version C présente sur `main` est multithread. La branche `serveur/sequentiel` conserve la référence séquentielle. Le protocole de la V1 n’est pas chiffré.

### Tester une déconnexion

Avec le serveur C lancé, depuis la racine :

~~~bash
python3 V1_C/tests/test_deconnexion.py
~~~

Le script annonce 583 octets, en envoie 10 et garde la connexion ouverte. Pendant cette attente, lancer le client C, puis fermer le client incomplet avec Entrée et relancer le client C. Les autres demandes doivent continuer à recevoir leur confirmation.

### Mesurer les performances

Après compilation du client C et lancement du serveur correspondant :

~~~bash
python3 V1_C/test_performances.py multithread 5
~~~

Dans le code C actuellement présent sur `main`, `listen()` utilise un backlog de **5**. Le second argument du script est une étiquette à renseigner selon le serveur réellement lancé : il ne modifie pas le backlog. De même, `sequentiel` et `multithread` ne sélectionnent pas automatiquement une version du serveur.

Par défaut, le script répète trois fois les charges de 1, 2, 5, 10 et 20 clients. Il enregistre les réussites, les échecs, le temps total, le temps moyen des réponses réussies et le débit, dans un CSV distinct avec un journal d’erreurs.

Les campagnes archivées dans `V1_C/resultats/` portent le libellé `backlog-64`. Pour reproduire cette configuration, adapter `listen()` à 64 dans les deux versions, recompiler et redémarrer le bon serveur avant chaque campagne. Le script ne vérifie pas cette correspondance. Les mesures sur une même machine incluent le lancement des clients et l’attente des réponses.

## En cas de problème

| Message ou symptôme | Vérification |
| --- | --- |
| `Connection refused` | Démarrer le serveur correspondant à la version du client. |
| `Address already in use` | Arrêter l’autre serveur qui occupe le port 7891. |
| Clé ou jeton introuvable | Effectuer la préparation locale du certificat et du jeton. |
| `CERTIFICATE_VERIFY_FAILED` | Vérifier le certificat approuvé, sa validité et le nom `localhost`, sans désactiver la validation. |
| `No module named pydenticon` | Activer le venv dans ce terminal et installer `requirements.txt`. |
| `No module named V2_Python` | Lancer les commandes `python -m …` depuis la racine du dépôt. |

La clé privée, le jeton et le venv restent locaux. Pour une nouvelle copie du dépôt, reprendre la préparation locale ; pour quitter le venv, utiliser `deactivate`.
