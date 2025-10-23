# modulo: frame
# formato: stx(1) | len(2) | seq(1) | payload(n) | crc(k)

stx = 0x7e

def _as_int(x):
    return int(x,16) if isinstance(x,str) and x.lower().startswith("0x") else int(x)

def _leer_params_crc(p: dict):
    ancho = int(p.get("crc_width") or p.get("width"))
    poly  = _as_int(p.get("crc_poly") or p.get("poly"))
    init  = _as_int(p.get("crc_init") or p.get("init"))
    xorout= _as_int(p.get("crc_xorout") or p.get("xorout"))
    refin = str(p.get("crc_refin") or p.get("refin")).lower() == "true"
    refout= str(p.get("crc_refout") or p.get("refout")).lower() == "true"
    return ancho, poly, init, xorout, refin, refout

def empaquetar_trama(seq: int, carga: bytes, params_crc: dict) -> bytes:
    from crc.crc import crc_a_bytes
    ancho, poly, init, xorout, refin, refout = _leer_params_crc(params_crc)
    cuerpo = bytes([seq]) + carga
    c = crc_a_bytes(cuerpo, ancho, poly, init, xorout, refin, refout)
    l = len(cuerpo) + len(c)
    return bytes([stx]) + l.to_bytes(2,"big") + cuerpo + c

def intentar_desempaquetar(buf: bytearray, params_crc: dict):
    # retorna lista de (seq, payload, ok_crc)
    from crc.crc import calcular_crc
    ancho, poly, init, xorout, refin, refout = _leer_params_crc(params_crc)
    tam_crc = (ancho + 7) // 8
    tramas = []
    i = 0
    while True:
        j = buf.find(bytes([stx]), i)
        if j < 0:
            del buf[:i]; break
        if len(buf) < j + 3:
            del buf[:j]; break
        l = int.from_bytes(buf[j+1:j+3],"big")
        fin = j + 3 + l
        if len(buf) < fin:
            del buf[:j]; break
        cuerpo = buf[j+3:fin]
        if len(cuerpo) < 1 + tam_crc:
            del buf[:fin]; continue
        seq = cuerpo[0]
        payload = cuerpo[1:-tam_crc]
        crc_rx = int.from_bytes(cuerpo[-tam_crc:], "big")
        calc = calcular_crc(bytes([seq]) + payload, ancho, poly, init, xorout, refin, refout)
        tramas.append((seq, payload, calc == crc_rx))
        del buf[:fin]; i = 0
    return tramas
