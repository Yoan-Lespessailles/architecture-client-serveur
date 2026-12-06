/******************** SERVER CODE ********************/

#include <stdio.h>
#include <sys/socket.h>
#include <netinet/in.h>
#include <unistd.h>
#include <stdint.h>
#include <stdlib.h>
#include <errno.h>
#include <pthread.h>
#include <string.h>

#include "database.h"
#include "transfert.h"
#include "levenshtein.h"

static int traiterClient(int newSocket, const Document *data, int nbFichiers)
{
    uint32_t tailleReseau;

    if (recevoirTout(newSocket, &tailleReseau, sizeof(tailleReseau)) == -1)
    {
        fprintf(stderr, "Impossible de recevoir la taille du document.\n");
        return 1;
    }

    uint32_t taille = ntohl(tailleReseau);

    if (taille > TAILLE_MAX_DOCUMENT)
    {
        fprintf(stderr, "Le document reçu dépasse la taille maximale.\n");
        return 1;
    }

    char *contenu = malloc((size_t)taille + 1);
    if (contenu == NULL)
    {
        perror("malloc");
        return 1;
    }

    if (recevoirTout(newSocket, contenu, taille) == -1)
    {
        fprintf(stderr, "Le document reçu est incomplet.\n");
        free(contenu);
        return 1;
    }

    contenu[taille] = '\0';
    printf("\nDocument reçu (%zu octets) :\n%s\n", (size_t)taille, contenu);

    for (int i = 0; i < nbFichiers; i++)
    {
        size_t longueurMax = 0;
        size_t distance = calculDistance(contenu, data[i].contenu, &longueurMax);

        if (distance == SIZE_MAX)
        {
            fprintf(stderr, "Calcul impossible pour %s\n", data[i].nom);
            continue;
        }

        /* Deux textes vides sont identiques. On évite ainsi de diviser par zéro. */
        double similarite = 100.0;
        if (longueurMax > 0)
        {
            similarite = 100.0 - (100.0 * distance / longueurMax);
        }

        printf("%s : similarité = %.2f %% (distance = %zu)\n",
               data[i].nom, similarite, distance);
    }

    free(contenu);

    if (envoyerTout(newSocket, "OK", 2) == -1)
    {
        fprintf(stderr, "Impossible de confirmer la réception.\n");
        return 1;
    }

    return 0;
}

typedef struct
{
    int socketClient;
    const Document *data;
    int nbFichiers;
} ContexteClient;

static pthread_mutex_t mutexClients = PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t clientsTermines = PTHREAD_COND_INITIALIZER;
static size_t clientsActifs = 0;

static void *executerClient(void *argument)
{
    ContexteClient *client = argument;

    if (traiterClient(client->socketClient, client->data,
                      client->nbFichiers) != 0)
    {
        fprintf(stderr, "Le traitement du client a échoué.\n");
    }

    close(client->socketClient);
    free(client);

    /* Signaler la fin du traitement au thread principal. */
    pthread_mutex_lock(&mutexClients);
    clientsActifs--;
    pthread_cond_signal(&clientsTermines);
    pthread_mutex_unlock(&mutexClients);

    return NULL;
}

int main(void)
{
    /*---- Charger les documents de la base ----*/
    int nbFichiers = 0;
    Document *data = chargerDocuments("database", &nbFichiers);

    printf("Nombre de documents : %d\n", nbFichiers);

    for (int i = 0; i < nbFichiers; i++)
    {
        printf("\n===== %s =====\n", data[i].nom);
        printf("%s\n", data[i].contenu);
    }

    /*---- Créer la socket d'écoute ----*/
    int welcomeSocket = socket(AF_INET, SOCK_STREAM, 0);
    if (welcomeSocket == -1)
    {
        perror("socket");
        libererDocuments(data, nbFichiers);
        return 1;
    }

    int resultat = 1;

    /*---- Configurer l'adresse du serveur ----*/
    struct sockaddr_in serverAddr = {0};
    serverAddr.sin_family = AF_INET;
    serverAddr.sin_port = htons(7891);
    serverAddr.sin_addr.s_addr = htonl(INADDR_LOOPBACK);

    if (bind(welcomeSocket, (struct sockaddr *)&serverAddr, sizeof(serverAddr)) == -1)
    {
        perror("bind");
        goto nettoyage;
    }

    if (listen(welcomeSocket, 5) == -1)
    {
        perror("listen");
        goto nettoyage;
    }

    printf("\nEn écoute sur 127.0.0.1:7891...\n");

    while (1)
    {
        /* Attendre la prochaine connexion. */
        int newSocket = accept(welcomeSocket, NULL, NULL);

        if (newSocket == -1)
        {
            if (errno == EINTR)
            {
                continue; /* L'attente a été interrompue. On réessaie. */
            }

            perror("accept");
            resultat = 1;
            break; /* Sortir de la boucle et passer au nettoyage. */
        }

        /* Allouer un contexte distinct pour chaque client. */
        ContexteClient *client = malloc(sizeof *client);
        if (client == NULL)
        {
            perror("malloc");
            close(newSocket);
            continue;
        }

        client->socketClient = newSocket;
        client->data = data;
        client->nbFichiers = nbFichiers;

        /* Compter le client avant de lancer le thread, qui peut finir très vite. */
        pthread_mutex_lock(&mutexClients);
        clientsActifs++;
        pthread_mutex_unlock(&mutexClients);

        pthread_t threadClient;
        int erreur = pthread_create(&threadClient, NULL, executerClient, client);

        if (erreur != 0)
        {
            fprintf(stderr, "pthread_create : %s\n", strerror(erreur));

            pthread_mutex_lock(&mutexClients);
            clientsActifs--;
            pthread_mutex_unlock(&mutexClients);

            close(newSocket);
            free(client);
            continue;
        }

        /* Les ressources du thread seront récupérées à sa fin. */
        pthread_detach(threadClient);
    }

nettoyage:
    close(welcomeSocket);
    pthread_mutex_lock(&mutexClients);
    while (clientsActifs > 0)
    {
        pthread_cond_wait(&clientsTermines, &mutexClients);
    }
    pthread_mutex_unlock(&mutexClients);
    libererDocuments(data, nbFichiers);
    return resultat;
}