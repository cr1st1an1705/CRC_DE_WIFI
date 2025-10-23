crc_wifi tcp + crc

uso:
1) copia .env.example a .env
   - servidor: rol=servidor, host=0.0.0.0, puerto=5000
   - cliente:  rol=cliente,  host=ip_del_servidor, puerto=5000
2) servidor gui:
   .\.venv\scripts\python.exe -m app.gui --rol servidor --host 0.0.0.0 --puerto 5000
3) cliente gui:
   .\.venv\scripts\python.exe -m app.gui --rol cliente --host 192.168.x.x --puerto 5000
