bind = "0.0.0.0:8000"
# gunicorn writes its control socket into the home directory, and nobody has none.
control_socket_disable = True
preload_app = True
