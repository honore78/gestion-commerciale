"""import pymysql
pymysql.install_as_MySQLdb()

import autocomplete_light
autocomplete_light.autodiscover()
"""

import pymysql
pymysql.install_as_MySQLdb()

# ✅ Pour Django Autocomplete Light (DAL)
try:
    import dal
    # pas besoin d'appeler autodiscover(), DAL gère ça via apps.py
except ImportError:
    pass

