import os 
import time

from fritzconnection import FritzConnection

userFile=os.getenv('FRITZBOX_USER_FILE', '/run/secrets/user')
passwordFile=os.getenv('FRITZBOX_PASSWORD_FILE', '/run/secrets/password')

with open(userFile, 'r', encoding='utf-8') as userFile:
    user = userFile.read()
with open(passwordFile, 'r', encoding='utf-8') as passwordFile:
    password = passwordFile.read()

address=os.getenv('FRITZBOX_ADDRESS', 'fritz.box')
file=os.getenv('PUBLIC_ADDRESS_FILE', '/out/public_address')
outputPrefix=os.getenv('OUTPUT_PREFIX', '')
intervall=int(os.getenv('INTERVALL', '300'))


def write_atomic(path, content):
    # Erst in eine temporäre Datei im selben Verzeichnis schreiben, dann ersetzen. So sieht ein
    # Leser (z. B. der File-Provider von Traefik) nie eine leere oder halbe Datei. Die Endung
    # .tmp liest Traefik nicht. Setzt voraus, dass das Verzeichnis gemountet ist, nicht die Datei.
    tmp = f"{path}.tmp"
    with open(tmp, 'w', encoding='utf-8') as output:
        output.write(content)
        output.flush()
        os.fsync(output.fileno())
    os.replace(tmp, path)


last_external_ip = None

while True:
    # Fehler (FRITZ!Box nicht erreichbar, Neustart, Timeout) beenden das Skript nicht mehr,
    # sondern werden protokolliert und im nächsten Intervall erneut versucht.
    try:
        fc = FritzConnection(address=address, user=user, password=password)
        external_ip = fc.call_action('WANIPConn1', 'GetExternalIPAddress')['NewExternalIPAddress']

        if external_ip and external_ip != last_external_ip:
            write_atomic(file, f"{outputPrefix}{external_ip}")
            last_external_ip = external_ip

            print(f"Public IP: {external_ip}", flush=True)
    except Exception as e:
        print(f"Error: {type(e).__name__}: {e}", flush=True)

    time.sleep(intervall)
