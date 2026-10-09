"""Small temporary demo server; no request bodies or filenames in access logs."""
import os

bind = "0.0.0.0:" + os.environ.get("PORT", "10000")
workers = 1
worker_class = "gthread"
threads = 2
timeout = 30
accesslog = None
errorlog = "-"
loglevel = "warning"
