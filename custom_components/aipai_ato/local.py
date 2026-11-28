"""Kontofreie W01-Identität über den in der App belegten LAN-Lesepfad."""
import asyncio
import ipaddress
from itertools import islice


READ_IDENTITY = '/?sta=getip&callback=1'


def private_host(host):
    try:
        address = ipaddress.ip_address(host)
    except ValueError as error:
        raise ValueError('IPv4-Adresse erforderlich') from error
    if address.version != 4 or not address.is_private or address.is_loopback or address.is_link_local or address.is_unspecified:
        raise ValueError('Lokale IPv4-Adresse erforderlich')
    return str(address)


def parse_identity(raw, host, expected_serial=None):
    host = private_host(host)
    fields = raw.strip().split(',')
    if len(fields) != 4 or fields[0].strip() != host or fields[3].strip() != 'W01':
        raise ValueError('Keine bestätigte W01-Identität')
    serial = fields[1].strip()
    if not serial.isascii() or not serial.isdecimal() or len(serial) > 64:
        raise ValueError('Ungültige Gerätekennung')
    if expected_serial is not None and serial != expected_serial:
        raise ValueError('Andere Gerätekennung')
    return {'host': host, 'serial': serial, 'model': 'W01'}


class LocalAtoClient:
    def __init__(self, session, host, serial=None):
        self.session = session
        self.host = private_host(host)
        self.serial = serial

    async def read(self):
        import aiohttp
        async with self.session.get(
            f'http://{self.host}{READ_IDENTITY}',
            timeout=aiohttp.ClientTimeout(total=3), allow_redirects=False,
        ) as response:
            if response.status != 200:
                raise ConnectionError('Keine lokale Geräteantwort')
            raw = b''
            async for chunk in response.content.iter_chunked(256):
                raw += chunk
                if len(raw) > 1024:
                    raise ValueError('Zu große Identitätsantwort')
        identity = parse_identity(raw.decode('utf-8'), self.host, self.serial)
        return {'local_status': 'Erkannt', 'identity': identity}

    async def close(self):
        # Die HTTP-Sitzung gehört Home Assistant, nicht diesem Adapter.
        pass


async def scan(hass):
    from homeassistant.components import network
    from homeassistant.helpers.aiohttp_client import async_get_clientsession
    session = async_get_clientsession(hass)
    hosts = set()
    for adapter in await network.async_get_adapters(hass):
        if not adapter.get('enabled'):
            continue
        for ip in adapter.get('ipv4', []):
            try:
                net = ipaddress.ip_network(f"{ip['address']}/{ip['network_prefix']}", strict=False)
                private_host(ip['address'])
            except (KeyError, ValueError):
                continue
            # Keine großen fremden Netze oder aus Adressen geratene Netzmasken.
            if net.version == 4 and net.num_addresses <= 256:
                hosts.update(str(host) for host in islice(net.hosts(), 256 - len(hosts)))
    semaphore = asyncio.Semaphore(24)
    async def probe(host):
        import aiohttp
        async with semaphore:
            try:
                result = await LocalAtoClient(session, host).read()
                return result['identity']
            except (aiohttp.ClientError, OSError, TimeoutError, ValueError, UnicodeError):
                return None
    found = await asyncio.gather(*(probe(host) for host in sorted(hosts)))
    # Gleiche Seriennummer an mehreren Adressen nicht ohne Aufklärung auswählen.
    counts = {}
    for identity in filter(None, found):
        counts.setdefault(identity['serial'], []).append(identity)
    return [rows[0] for rows in counts.values() if len(rows) == 1]
