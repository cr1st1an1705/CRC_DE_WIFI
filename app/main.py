# modulo: app.main
# consola simple para enviar lineas por tcp con crc

import os, sys, argparse
from link.tcp import enlace_tcp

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

def imprimir(seq, texto, payload):
    try: print(f"rx seq={seq}: {texto}")
    except Exception: pass

def main():
    env = {k.lower():v for k,v in os.environ.items()}
    env.update(cargar_env())

    p = argparse.ArgumentParser(description="crc wifi tcp")
    p.add_argument("--rol", default=env.get("rol","servidor"))
    p.add_argument("--host", default=env.get("host","0.0.0.0"))
    p.add_argument("--puerto", type=int, default=int(env.get("puerto","5000")))
    args = p.parse_args()

    enl = enlace_tcp(args.rol, args.host, args.puerto, params_crc(env), on_mensaje=imprimir)
    enl.iniciar()
    print("listo. escribe y enter. ctrl+c para salir.")
    try:
        while True:
            linea = sys.stdin.readline()
            if not linea: continue
            ok = enl.enviar(linea.rstrip("\r\n").encode("utf-8"))
            print(f"tx ok={ok}")
    except KeyboardInterrupt:
        pass
    finally:
        enl.detener()

if __name__ == "__main__":
    main()
