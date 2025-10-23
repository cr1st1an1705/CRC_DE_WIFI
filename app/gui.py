# modulo: app.gui
# gui segun boceto:
# izquierda = entrada verde + boton gris
# derecha   = dos cajas verdes con scroll: texto y crc

import os, argparse, queue, tkinter as tk
from tkinter import scrolledtext, messagebox
from link.tcp import enlace_tcp
from crc.crc import crc_a_bytes

# ------- config -------
def cargar_env(path=".env"):
    env = {}
    if not os.path.exists(path): return env
    with open(path,"r",encoding="ascii",errors="ignore") as f:
        for l in f:
            l=l.strip()
            if not l or l.startswith("#"): continue
            if "=" in l:
                k,v=l.split("=",1); env[k.strip().lower()]=v.strip()
    return env

def params_crc(env):
    return {
        "crc_width": int(env.get("crc_width","16")),
        "crc_poly": env.get("crc_poly","0x1021"),
        "crc_init": env.get("crc_init","0xffff"),
        "crc_xorout": env.get("crc_xorout","0x0000"),
        "crc_refin": env.get("crc_refin","false"),
        "crc_refout": env.get("crc_refout","false"),
    }

def _as_int(x): return int(x,16) if isinstance(x,str) and x.lower().startswith("0x") else int(x)

def leer_crc(p):
    a = int(p["crc_width"]); po=_as_int(p["crc_poly"]); ini=_as_int(p["crc_init"]); xo=_as_int(p["crc_xorout"])
    ri = str(p["crc_refin"]).lower()=="true"; ro=str(p["crc_refout"]).lower()=="true"
    return a,po,ini,xo,ri,ro

# ------- bits -------
def es_bits(s: str) -> bool:
    t = "".join(ch for ch in s if ch in "01"); return len(t)>0 and all(ch in "01" for ch in t)

def bits_a_bytes(s: str) -> bytes:
    t = "".join(ch for ch in s if ch in "01")
    if len(t)%8!=0: t = t.zfill((len(t)+7)//8*8)
    out = bytearray()
    for i in range(0,len(t),8): out.append(int(t[i:i+8],2))
    return bytes(out)

def bytes_a_bits(b: bytes) -> str:
    return " ".join(f"{x:08b}" for x in b)

def gen_bits(ancho:int, poly:int) -> str:
    return format(poly, f"0{ancho}b")

# ------- gui -------
class app_gui:
    def __init__(self, root, rol, host, puerto, pcrc):
        self.root = root
        self.root.title("crc wifi gui")
        self.cola = queue.Queue()
        self.pcrc = pcrc
        self.ancho, self.poly, self.ini, self.xo, self.ri, self.ro = leer_crc(pcrc)

        # colores
        col_naranja = "#e67e22"; col_azul="#3b6ea5"; col_verde="#66a95f"; col_gris="#c8c8c8"; col_negro="#111111"

        # grid 3 columnas: izquierda | separador | derecha
        root.configure(bg=col_azul)
        root.grid_columnconfigure(0, weight=1, minsize=420)
        root.grid_columnconfigure(1, weight=0, minsize=6)
        root.grid_columnconfigure(2, weight=1, minsize=420)
        root.grid_rowconfigure(2, weight=1)

        tk.Label(root, text="mensajes para enviar", bg=col_naranja, fg="white").grid(row=0, column=0, sticky="nsew")
        tk.Label(root, text="apartado para recibir", bg=col_naranja, fg="white").grid(row=0, column=2, sticky="nsew")
        tk.Frame(root, bg=col_negro, width=6).grid(row=0, column=1, rowspan=3, sticky="ns")

        # izquierda
        izq = tk.Frame(root, bg=col_azul); izq.grid(row=1, column=0, sticky="nsew", padx=(8,3), pady=8)
        izq.grid_columnconfigure(0, weight=1)

        tk.Label(izq, text="mensaje o crc:", bg=col_azul, fg="white").grid(row=0, column=0, sticky="w")
        self.tx = tk.Entry(izq, width=60, bg=col_verde)
        self.tx.grid(row=1, column=0, sticky="ew", pady=(2,10))
        self.tx.bind("<Return>", lambda e: self.enviar())

        self.btn = tk.Button(izq, text="enviar", command=self.enviar, bg=col_gris)
        self.btn.grid(row=2, column=0, sticky="w")

        # derecha
        der = tk.Frame(root, bg=col_azul); der.grid(row=1, column=2, sticky="nsew", padx=(3,8), pady=8)
        der.grid_columnconfigure(0, weight=1)
        der.grid_rowconfigure(3, weight=1)

        tk.Label(der, text="mensaje de texto recibido es:", bg=col_azul, fg="white").grid(row=0, column=0, sticky="w")
        self.rx_texto = scrolledtext.ScrolledText(der, height=10, bg=col_verde)
        self.rx_texto.grid(row=1, column=0, sticky="nsew", pady=(2,10))

        tk.Label(der, text="mensaje de crc recibido es:", bg=col_azul, fg="white").grid(row=2, column=0, sticky="w")
        self.rx_crc = scrolledtext.ScrolledText(der, height=10, bg=col_verde)
        self.rx_crc.grid(row=3, column=0, sticky="nsew")

        # enlace tcp
        try:
            self.enlace = enlace_tcp(rol, host, puerto, pcrc, on_mensaje=self._enqueue_rx)
            self.enlace.iniciar()
        except Exception as e:
            messagebox.showerror("error", f"no se pudo iniciar: {e}"); raise

        self.root.after(50, self._drenar)

    def _append_texto(self, s:str): self.rx_texto.insert("end", s+"\n"); self.rx_texto.see("end")
    def _append_crc(self, s:str):   self.rx_crc.insert("end", s+"\n");   self.rx_crc.see("end")

    def _enqueue_rx(self, seq:int, texto:str, payload:bytes):
        cuerpo = bytes([seq]) + payload
        c = crc_a_bytes(cuerpo, self.ancho, self.poly, self.ini, self.xo, self.ri, self.ro)
        bits_crc  = bytes_a_bits(c)
        bits_msg  = bytes_a_bits(payload)
        bits_gen  = gen_bits(self.ancho, self.poly)
        self.cola.put(("t", f"mensaje recibido: {texto}"))
        self.cola.put(("c", f"crc recibido: {bits_crc}"))
        self.cola.put(("c", f"bits recibidos: {bits_msg}"))
        self.cola.put(("c", f"polinomio generador: {bits_gen}"))

    def _drenar(self):
        try:
            while True:
                t, s = self.cola.get_nowait()
                if t=="t": self._append_texto(s)
                else: self._append_crc(s)
        except queue.Empty:
            pass
        self.root.after(50, self._drenar)

    def enviar(self):
        entrada = self.tx.get()
        if not entrada: return
        datos = bits_a_bytes(entrada) if es_bits(entrada) else entrada.encode("utf-8")
        self.enlace.enviar(datos)
        self.tx.delete(0,"end")

def main():
    env = {k.lower():v for k,v in os.environ.items()}; env.update(cargar_env())
    ap = argparse.ArgumentParser(description="gui crc wifi tcp")
    ap.add_argument("--rol", default=env.get("rol","servidor"))
    ap.add_argument("--host", default=env.get("host","0.0.0.0"))
    ap.add_argument("--puerto", type=int, default=int(env.get("puerto","5000")))
    args = ap.parse_args()
    pcrc = params_crc(env)
    root = tk.Tk()
    app = app_gui(root, args.rol, args.host, args.puerto, pcrc)
    root.protocol("WM_DELETE_WINDOW", lambda: (app.enlace.detener(), root.destroy()))
    root.mainloop()

if __name__ == "__main__":
    main()
