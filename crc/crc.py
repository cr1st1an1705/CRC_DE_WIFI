# modulo: crc
# objetivo: calcular crc parametrico

def reflejar(v: int, w: int) -> int:
    # refleja w bits de v
    r = 0
    for _ in range(w):
        r = (r << 1) | (v & 1)
        v >>= 1
    return r

def calcular_crc(
    datos: bytes,   # mensaje crudo
    ancho: int,     # ancho del crc en bits
    polinomio: int, # polinomio generador sin el msb implicito
    inicio: int,    # valor inicial del registro
    xor_salida: int,# valor xor final
    ref_entrada: bool, # reflejo de entrada
    ref_salida: bool   # reflejo de salida
) -> int:
    mascara = (1 << ancho) - 1
    bit_alto = 1 << (ancho - 1)
    reg = inicio & mascara

    if ref_entrada:
        polinomio = reflejar(polinomio, ancho)

    for b in datos:
        if ref_entrada:
            b = reflejar(b, 8)
        reg ^= (b << (ancho - 8)) & mascara
        for _ in range(8):
            if reg & bit_alto:
                reg = ((reg << 1) ^ polinomio) & mascara
            else:
                reg = (reg << 1) & mascara

    if ref_salida:
        reg = reflejar(reg, ancho)

    return (reg ^ xor_salida) & mascara

def crc_a_bytes(
    datos: bytes, ancho: int, polinomio: int, inicio: int, xor_salida: int, ref_entrada: bool, ref_salida: bool
) -> bytes:
    v = calcular_crc(datos, ancho, polinomio, inicio, xor_salida, ref_entrada, ref_salida)
    n = (ancho + 7) // 8
    return v.to_bytes(n, byteorder="big")
