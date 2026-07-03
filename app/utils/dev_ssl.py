from datetime import datetime, timedelta, timezone
import ipaddress
import socket
from pathlib import Path


def _local_ip_addresses():
    addresses = {'127.0.0.1', '::1'}
    hostname = socket.gethostname()

    for name in {hostname, socket.getfqdn()}:
        try:
            for result in socket.getaddrinfo(name, None):
                addresses.add(result[4][0])
        except socket.gaierror:
            continue

    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.connect(('8.8.8.8', 80))
            addresses.add(sock.getsockname()[0])
    except OSError:
        pass

    return sorted(addresses)


def ensure_dev_certificate(instance_path):
    try:
        from cryptography import x509
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import rsa
        from cryptography.x509.oid import NameOID
    except ImportError as exc:
        raise RuntimeError(
            'HTTPS voice chat from phones needs the cryptography package. '
            'Run: .\\venv\\Scripts\\python.exe -m pip install -r requirements.txt'
        ) from exc

    cert_dir = Path(instance_path) / 'dev_ssl'
    cert_path = cert_dir / 'campussphere-dev.crt'
    key_path = cert_dir / 'campussphere-dev.key'
    if cert_path.exists() and key_path.exists():
        return str(cert_path), str(key_path)

    cert_dir.mkdir(parents=True, exist_ok=True)
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    subject = issuer = x509.Name([
        x509.NameAttribute(NameOID.COMMON_NAME, 'CampusSphere local development'),
    ])

    alt_names = [
        x509.DNSName('localhost'),
        x509.DNSName(socket.gethostname()),
    ]
    for address in _local_ip_addresses():
        try:
            alt_names.append(x509.IPAddress(ipaddress.ip_address(address)))
        except ValueError:
            pass

    now = datetime.now(timezone.utc)
    certificate = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(issuer)
        .public_key(private_key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(minutes=5))
        .not_valid_after(now + timedelta(days=365))
        .add_extension(x509.SubjectAlternativeName(alt_names), critical=False)
        .sign(private_key, hashes.SHA256())
    )

    key_path.write_bytes(private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.TraditionalOpenSSL,
        encryption_algorithm=serialization.NoEncryption(),
    ))
    cert_path.write_bytes(certificate.public_bytes(serialization.Encoding.PEM))

    return str(cert_path), str(key_path)
