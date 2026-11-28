"""Private Verbindungsdateien prüfen, ohne Inhalte zu protokollieren."""


def normalize_connection(value):
    if not isinstance(value, dict):
        raise ValueError('Ungültige Verbindungsdatei')
    serial = str(value.get('serial', '')).strip()
    if not serial or len(serial) > 64 or not serial.isascii() or not serial.isdecimal():
        raise ValueError('Ungültige Seriennummer')
    host = value.get('host', 'mqtt.doseen.com')
    port = value.get('port', 8083)
    if host != 'mqtt.doseen.com' or port != 8083 or value.get('path', '/mqtt') != '/mqtt':
        raise ValueError('Verbindungsdatei gehört nicht zum bekannten AiPai-Dienst')
    for key in ('username', 'password'):
        if not isinstance(value.get(key), str) or not 0 < len(value[key]) <= 256:
            raise ValueError('Verbindungsdatei enthält keinen gültigen Zugang')
    return dict(connection='cloud', serial=serial, host=host, port=port,
                username=value['username'], password=value['password'])
