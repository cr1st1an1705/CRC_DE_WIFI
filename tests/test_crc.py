from crc.crc import calcular_crc
def test_crc_ccitt_false():
    datos = b'123456789'
    v = calcular_crc(datos, 16, 0x1021, 0xffff, 0x0000, False, False)
    assert v == 0x29b1
