"""Подстановка IP для имени стенда без правки hosts (аналог curl --resolve).

Если задана переменная CLOUDAPP_RESOLVE, соединения к хосту из CLOUDAPP_URL открываются
на этот IP. Имя в SNI, заголовке Host и при проверке сертификата остаётся прежним.
"""
import os
from urllib.parse import urlparse

import urllib3.util.connection as conn

_ip = os.environ.get("CLOUDAPP_RESOLVE")
_name = urlparse(os.environ.get("CLOUDAPP_URL", "")).hostname

if _ip and _name:
    _orig = conn.create_connection

    def _create_connection(address, *args, **kwargs):
        host, port = address
        if host == _name:
            host = _ip
        return _orig((host, port), *args, **kwargs)

    conn.create_connection = _create_connection
