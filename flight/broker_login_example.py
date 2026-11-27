# Private broker login for the spacecraft.
#
# 1. Make a copy of this file named broker_login.py (same folder).
# 2. Fill in the three values from your HiveMQ Cloud console:
#      HOST     -> Overview tab, "Cluster URL" (no https://, no port)
#      USER     -> the spacecraft login you created under Access Management (for example dm1-spacecraft)
#      PASSWORD -> that login's password
# 3. Upload broker_login.py to the Pico with the other flight files, and add it to your Wokwi project.
#
# broker_login.py is listed in .gitignore, so your password never goes into the GitHub repo.
# Anyone who opens your shared Wokwi project can read it, so use the spacecraft login here (never the
# ground login) and change its password after each session.

HOST = "your-cluster-id.s1.eu.hivemq.cloud"
USER = "dm1-spacecraft"
PASSWORD = "change-me"
