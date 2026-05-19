import socket
import threading
import sys

HOST = 'localhost'
PORT = 5000

try:
    client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    client.connect((HOST, PORT))
except ConnectionRefusedError:
    print('[ERROR] No se pudo conectar. Asegurate de que server.py esta corriendo.')
    sys.exit(1)

nombre = input('Ingresa tu nombre: ').strip()
if not nombre:
    nombre = 'Anonimo'
client.sendall(nombre.encode())

def recibir():
    while True:
        try:
            data = client.recv(1024).decode()
            if data:
                print(f'\r{data}')
                print('Tu: ', end='', flush=True)
            else:
                break
        except:
            break

threading.Thread(target=recibir, daemon=True).start()

print('Conectado. Escribe mensajes (escribe salir para terminar)\n')
try:
    while True:
        print('Tu: ', end='', flush=True)
        mensaje = input()
        if not mensaje.strip():
            continue
        client.sendall(mensaje.encode())
        if mensaje.lower() == 'salir':
            break
except KeyboardInterrupt:
    pass
finally:
    client.close()
