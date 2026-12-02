# import os
# import sys

# path = "/home/YOURNAME/cafe_build"
# if path not in sys.path:
#     sys.path.insert(0, path)

# os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"
# os.environ["DEBUG"] = "0"
# os.environ["SECRET_KEY"] = "PASTE-YOUR-LONG-SECRET-KEY-HERE"
# os.environ["ALLOWED_HOSTS"] = "YOURNAME.pythonanywhere.com"
# os.environ["CSRF_TRUSTED_ORIGINS"] = "https://YOURNAME.pythonanywhere.com"
# os.environ["SITE_URL"] = "https://YOURNAME.pythonanywhere.com"

# from django.core.wsgi import get_wsgi_application
# application = get_wsgi_application()

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
application = get_wsgi_application()