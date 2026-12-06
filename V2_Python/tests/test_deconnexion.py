import socket
import struct

with socket.create_connection(("127.0.0.1", 7891), timeout=5) as client:
    # Annoncer 583 octets, mais n’en envoyer que 10.
    client.sendall(struct.pack("!I", 583))
    client.sendall(b"0123456789")

    print("10 octets envoyés sur 583 annoncés.")
    print("Lance maintenant le client normal dans un autre terminal.")
    input("Après réception de son rapport, appuie sur Entrée ici : ")

print("Client incomplet déconnecté.")