#!/bin/sh
# What the learning container runs (`make setup` / `make start`): the course web site and JupyterLab.
# Ports are published on 127.0.0.1 only, so JupyterLab runs without a token.
trap 'exit 0' TERM INT
jupyter lab --ip=0.0.0.0 --no-browser --allow-root --IdentityProvider.token= &
python scripts/build_site.py --serve &
wait
