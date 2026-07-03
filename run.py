import errno
import os
import socket

from dotenv import load_dotenv

load_dotenv()

from app import create_app
from app.extensions import socketio
from app.utils.dev_ssl import ensure_dev_certificate

app = create_app(os.environ.get('FLASK_ENV', 'development'))


def _local_ip_address():
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.connect(('8.8.8.8', 80))
            return sock.getsockname()[0]
    except OSError:
        return 'localhost'


def _server_options():
    if os.environ.get('USE_HTTPS', '').lower() not in {'1', 'true', 'yes'}:
        return {}, 'http'

    certfile = os.environ.get('SSL_CERT_FILE')
    keyfile = os.environ.get('SSL_KEY_FILE')
    if not certfile or not keyfile:
        certfile, keyfile = ensure_dev_certificate(app.instance_path)

    return {'certfile': certfile, 'keyfile': keyfile}, 'https'

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    debug = os.environ.get('FLASK_ENV') == 'development'
    ssl_options, scheme = _server_options()

    if debug:
        print('\nUniLink is running in DEVELOPMENT mode')
        print('Emails will be printed to console (no SMTP required)')
        print('Email verification is disabled for all accounts\n')
    if scheme == 'https':
        print('HTTPS enabled for phone microphone access.')
        print(f'Open on this computer: https://localhost:{port}')
        print(f'Open on your phone: https://{_local_ip_address()}:{port}\n')

    try:
        socketio.run(app, host='0.0.0.0', port=port, debug=debug, **ssl_options)
    except OSError as exc:
        if exc.errno == errno.EADDRINUSE or getattr(exc, 'winerror', None) == 10048:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
                sock.bind(('0.0.0.0', 0))
                free_port = sock.getsockname()[1]
            print(f'Port {port} unavailable, starting on port {free_port}')
            if scheme == 'https':
                print(f'Open on your phone: https://{_local_ip_address()}:{free_port}\n')
            socketio.run(app, host='0.0.0.0', port=free_port, debug=debug, **ssl_options)
        else:
            raise

