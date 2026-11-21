import os
import socket
import threading


def _pipe(source, target):
    try:
        while data := source.recv(65536):
            target.sendall(data)
    except OSError:
        pass
    finally:
        for sock in (source, target):
            try:
                sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass


def _forward(local_port, host, port):
    server = socket.create_server(("127.0.0.1", local_port))

    def accept():
        while True:
            client, _ = server.accept()
            upstream = socket.create_connection((host, port))
            threading.Thread(target=_pipe, args=(client, upstream), daemon=True).start()
            threading.Thread(target=_pipe, args=(upstream, client), daemon=True).start()

    threading.Thread(target=accept, daemon=True).start()


def start_forwarding():
    for rule in filter(None, os.getenv("UI_FORWARD", "").split(",")):
        local, remote = rule.split("=")
        host, port = remote.split(":")
        _forward(int(local), host, int(port))


BROWSER_ARGS = ["--host-resolver-rules=MAP localhost 127.0.0.1"]
