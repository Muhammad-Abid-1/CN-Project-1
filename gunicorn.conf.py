"""Gunicorn (production WSGI server) settings, all overridable from the environment.

VM2:    GUNICORN_BIND=192.168.XX.20:8000   (lab IP only, not 0.0.0.0)
Docker: GUNICORN_BIND=0.0.0.0:8000         (container's own network namespace)
"""
import os

bind = os.environ.get("GUNICORN_BIND", "127.0.0.1:8000")
workers = int(os.environ.get("GUNICORN_WORKERS", "2"))
timeout = 30
preload_app = True  # create tables once in the master, before forking workers

# Access log to stdout -> journald (VM) or `docker logs` (container).
# X-Real-IP is the browser's address as seen by Nginx; X-Forwarded-Proto shows that Nginx
# terminated TLS (https) before forwarding over plain HTTP. (%(h)s is not logged: ProxyFix
# rewrites REMOTE_ADDR to the client IP, so it would not show the Nginx host.)
accesslog = "-"
errorlog = "-"
access_log_format = 'client=%({x-real-ip}i)s fwd_proto=%({x-forwarded-proto}i)s "%(r)s" %(s)s %(b)sB %(M)sms'
