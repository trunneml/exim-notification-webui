from config.logconfig import build_logging

bind = "0.0.0.0:8000"
# gunicorn writes its control socket into the home directory, and nobody has none.
control_socket_disable = True
preload_app = True
# gunicorn runs in prod only, never with DEBUG on.
logconfig_dict = build_logging(debug=False)
