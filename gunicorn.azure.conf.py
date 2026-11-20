"""Azure Linux web startup preparation; reviewed separately from Render configuration."""
import os
bind='0.0.0.0:'+os.environ.get('PORT','8000')
workers=1
worker_class='gthread'
threads=2
timeout=30
accesslog=None
errorlog='-'
loglevel='warning'
