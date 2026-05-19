import socket
import threading
import mysql.connector
from pymongo import MongoClient
from datetime import datetime

HOST = '0.0.0.0'
PORT = 5000
clientes = []
lock = threading.Lock()

try:
    db_mysql = mysql.connector.connect(
    host='localhost',
    user='chatuser',
    password='chat1234',
    database='chat_db'
)
    cursor = db_mysql.cursor()
    print('[BD] Conectado a MySQL ✔')
except Exception as e:
    print(f'[ERROR] MySQL: {e}')
    exit(1)

try:
    mongo_client = MongoClient('mongodb://localhost:27017/', serverSelectionTimeoutMS=3000)
    mongo_client.server_info()
    db_mongo = mongo_client['chat_db']
    print('[BD] Conectado a MongoDB ✔')
except Exception as e:
    print(f'[ERROR] MongoDB: {e}')
    exit(1)

def registrar_usuario(nombre):
    cursor.execute('SELECT id FROM usuarios WHERE nombre = %s', (nombre,))
    if not cursor.fetchone():
        email = f'{nombre.lower()}@chat.local'
        cursor.execute('INSERT INTO usuarios (nombre, email) VALUES (%s, %s)', (nombre, email))
        db_mysql.commit()
    if not db_mongo.usuarios.find_one({'nombre': nombre}):
        db_mongo.usuarios.insert_one({'nombre': nombre, 'mensajes': []})

def guardar_mensaje(nombre, contenido):
    try:
        cursor.execute('SELECT id FROM usuarios WHERE nombre = %s', (nombre,))
        fila = cursor.fetchone()
        if fila:
            cursor.execute('INSERT INTO mensajes (id_usuario, contenido) VALUES (%s, %s)', (fila[0], f'{nombre}: {contenido}'))
            db_mysql.commit()
        db_mongo.usuarios.update_one({'nombre': nombre}, {'$push': {'mensajes': {'contenido': contenido, 'fecha': datetime.now()}}})
    except Exception as e:
        print(f'[ERROR] Guardando mensaje: {e}')

def difundir(mensaje, remitente):
    with lock:
        for conn, nombre in clientes:
            if conn != remitente:
                try:
                    conn.sendall(mensaje.encode())
                except:
                    pass

def manejar_cliente(conn, addr):
    nombre = ''
    try:
        nombre = conn.recv(1024).decode().strip()
        registrar_usuario(nombre)
        with lock:
            clientes.append((conn, nombre))
        difundir(f'[Servidor] {nombre} se unio al chat.', conn)
        conn.sendall(f'[Servidor] Bienvenido {nombre}!'.encode())
        while True:
            data = conn.recv(1024).decode().strip()
            if not data or data.lower() == 'salir':
                break
            print(f'{nombre}: {data}')
            guardar_mensaje(nombre, data)
            difundir(f'{nombre}: {data}', conn)
    except:
        pass
    finally:
        with lock:
            clientes[:] = [(c, n) for c, n in clientes if c != conn]
        conn.close()
        if nombre:
            difundir(f'[Servidor] {nombre} salio del chat.', None)

server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
server.bind((HOST, PORT))
server.listen(10)
print(f'Servidor escuchando en puerto {PORT}...')

try:
    while True:
        conn, addr = server.accept()
        threading.Thread(target=manejar_cliente, args=(conn, addr), daemon=True).start()
except KeyboardInterrupt:
    print('\nServidor detenido.')
finally:
    server.close()
