"""Запуск exporter.py из комплекта без правки /etc/hosts: имя cloudapp.test резолвится в IP eth0 VM.
Проверка TLS не отключается (SNI и имя в сертификате остаются cloudapp.test)."""
import runpy, socket, sys
ip = sys.argv.pop(1)
_orig = socket.getaddrinfo
def getaddrinfo(host, *a, **k):
    return _orig(ip if host == "cloudapp.test" else host, *a, **k)
socket.getaddrinfo = getaddrinfo
sys.argv[0] = "exporter.py"
runpy.run_path("exporter.py", run_name="__main__")
