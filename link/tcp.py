# modulo: tcp
# enlace tcp para enviar y recibir con tramas y crc

import socket, threading, sys
from link.frame import empaquetar_trama, intentar_desempaquetar

class enlace_tcp:
    # maneja sockets y parsing
    def __init__(self, rol: str, host: str, puerto: int, params_crc: dict, on_mensaje=None):
        self.rol = rol.lower()              # "servidor" o "cliente"
        self.host = host
        self.puerto = int(puerto)
        self.params_crc = params_crc
        self.on_mensaje = on_mensaje        # callback(seq, texto, payload)
        self.seq = 0
        self.sock = None
        self.con = None
        self.buf = bytearray()
        self.lock = threading.Lock()
        self.vivo = False

    def iniciar(self):
        self.vivo = True
        if self.rol == "servidor":
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.sock.bind((self.host, self.puerto))
            self.sock.listen(1)
            threading.Thread(target=self._aceptar_loop, daemon=True).start()
        else:
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.sock.settimeout(3.0)
            try:
                self.sock.connect((self.host, self.puerto))
                self.con = self.sock
                threading.Thread(target=self._rx_loop, daemon=True).start()
            except Exception as e:
                try: sys.stdout.write(f"no se pudo conectar: {e}\n"); sys.stdout.flush()
                except Exception: pass

    def detener(self):
        self.vivo = False
        try:
            if self.con: self.con.close()
        except Exception: pass
        try:
            if self.sock: self.sock.close()
        except Exception: pass

    def _aceptar_loop(self):
        while self.vivo:
            try:
                c, addr = self.sock.accept()
                self.con = c
                self.con.settimeout(0.2)
                threading.Thread(target=self._rx_loop, daemon=True).start()
            except Exception:
                if not self.vivo: break

    def _rx_loop(self):
        while self.vivo and self.con:
            try:
                b = self.con.recv(4096)
                if not b: break
                self.buf.extend(b)
                for seq, payload, ok in intentar_desempaquetar(self.buf, self.params_crc):
                    if not ok:
                        continue
                    texto = ""
                    try: texto = payload.decode("utf-8", errors="ignore")
                    except Exception: pass
                    if self.on_mensaje:
                        try: self.on_mensaje(seq, texto, payload)
                        except Exception: pass
            except Exception:
                if not self.vivo: break

    def enviar(self, datos: bytes) -> bool:
        try:
            canal = self.con if self.rol == "servidor" else self.sock
            if not canal: return False
            s = self.seq; self.seq = (self.seq + 1) & 0xff
            trama = empaquetar_trama(s, datos, self.params_crc)
            with self.lock:
                canal.sendall(trama)
            return True
        except Exception:
            return False
