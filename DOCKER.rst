Docker Setup for c3sMembership
==============================


Services
--------

+---------------+-------------------------+-----------------+-------------+
| Service       | Description             | Profiles        | Ports       |
+===============+=========================+=================+=============+
| server        | Pyramid App             | | production    | 80: http    |
|               |                         | | staging       |             |
|               |                         | | development   |             |
+---------------+-------------------------+-----------------+-------------+
| mail          | Mailpit Test Mailserver | development     | 8025: http  |
+---------------+-------------------------+-----------------+-------------+
| tests         | Pyramid App             | testing         |             |
+---------------+-------------------------+-----------------+-------------+
| browser       | Selenium Chrome Browser | testing         |             |
+---------------+-------------------------+-----------------+-------------+
| documentation | Sphinx Build Service    | documentation   |             |
+---------------+-------------------------+-----------------+-------------+


Files
-----

    .
    ├── .env.example            # environment variables
    ├── compose.yaml            # service definitions for docker containers
    ├── Dockerfile              # build instructions for docker images
    │
    ├── docker-entrypoint.sh    # entrypoint for docker commands
    ├── docker_development.ini  # pyramid config file for docker environment
    ├── requirements.sh         # lock and upgrade pip packages for application contexts
    │
    └── DOCKER.rst              # this readme


Dependencies
------------

- `docker`_

.. _docker: https://docs.docker.com/engine/install/


Install
-------

Clone repository:

    git clone https://github.com/c3s/c3sMembership
    cd c3sMembership

Configure git user name/email/signing (optional):

    git config user.name "<NAME>"
    git config user.email "<EMAIL>"
    git config user.signingkey "<GPGKEYID>"
    git config commit.gpgsign true

Configure `/etc/hosts`:

    127.0.0.1   yes.test

Copy and configure `.env` example file, ensure to set especially all security relevant
variables like `MEMBERSHIP_API_AUTH_TOKEN`:

    cp .env.example .env
    xdg-open .env

    # uid/gid of your host user (to map the user/group of the files in the container)
    UID=<UID_OF_YOUR_USER>
    GID=<GID_OF_YOUR_USER>

    # use the mailhog test mail server
    MEMBERSHIP_MAIL_HOST=mail
    MEMBERSHIP_MAIL_PORT=1025
    MEMBERSHIP_MAIL_TO_CONSOLE=false

Build docker images:

    COMPOSE_PROFILES=development,testing,documentation docker compose build --pull

Initialize database:

    docker compose run --rm server initialize_c3sMembership_db development.ini


Run
---

Run all docker services and attach to the logs:

    docker compose up

Run a one-shot command on a new container and remove the container afterwards:

    docker compose run --rm <SERVICE> <COMMAND>
    docker compose run --rm server ls

Run a command on a running container:

    docker compose exec <SERVICE> <COMMAND>
    docker compose exec server ls

Open a bash on a container:

    docker compose [run --rm|exec] server bash

Stop all services:

    docker compose down --remove-orphans


Upgrade
-------

Upgrade pip packages:

    # upgrade
    docker compose run --rm server requirements.sh --upgrade

    # rebuild images with new packages
    COMPOSE_PROFILES=development,testing,documentation docker compose build --pull

    # check version diff and major upgrade changelogs for important packages
    git diff

    # update selenium image version to match pip version
    vi compose.yaml

    # rebuild images with new selenium version
    COMPOSE_PROFILES=development,testing,documentation docker compose build --pull
    docker compose run --rm browser

    # run tests
    docker compose run --rm tests

    # check installed packages for known vulnerabilities
    docker compose run --rm server pip-audit

    # push on staging
    membership@yes-staging STG % su membership
    cd ~
    source venv/bin/activate
    git pull
    pip install -e . -r requirements_staging.txt
    sudo /usr/bin/systemctl restart apache2

    # push on production
    membership@yes-production STG % su membership
    cd ~
    source venv/bin/activate
    git pull
    pip install -e . -r requirements_production.txt
    sudo /usr/bin/systemctl restart apache2

Develop
-------

Open web interface:

    xdg-open yes.test

Open mailhog:

    xdg-open yes.test:8025

Run tests:

    docker compose run --rm tests

Run tests multiple times from within the container:

    docker compose run --rm tests bash
    > ./test.sh
    > pytest c3smembership
    > pytest -v -x c3smembership

Run specific tests verbose, cancel on first error:

    > pytest -v -x c3smembership/tests/test_initialization.py -k test_main_correct

Run specific tests verbose, jump into pdb on first error, cancel afterwards:

    > pytests -v -x c3smembership/tests/test_initialization.py -k test_main_correct --pdb

Inspect screenshots of selenium tests:

    ls screenshots

Update translations after changing translatable texts (see
``docs/development/i18n.rst``):

    # 1. extract messages into the template (.pot)
    docker compose run --rm server pot-create \
        -c c3smembership/locale/lingua.cfg \
        -C TRANSLATORS: -w 80 --copyright-holder "C3S SCE" \
        --package-name c3smembership --package-version "$(cat VERSION)" \
        -o c3smembership/locale/c3smembership.pot c3smembership

    # 2. merge the template into the language files (.po)
    docker compose run --rm server pybabel update \
        -D c3smembership -d c3smembership/locale \
        -i c3smembership/locale/c3smembership.pot --previous -w 80

    # translate new and fuzzy messages in
    # c3smembership/locale/de/LC_MESSAGES/c3smembership.po

    # 3. compile the language files (.mo) and restart the server
    docker compose run --rm server pybabel compile \
        -D c3smembership -d c3smembership/locale --statistics
    docker compose restart server

Run the steps one by one and check each for errors: merging a template from a
failed extraction marks the existing translations as obsolete.

Build docs:

    docker compose run --rm documentation
    xdg-open docs/_build/html/index.html

Backup database:

    cp c3sMembership.db c3sMembership.db.$(date "+%Y-%m-%d_%H-%M-%S")

Migrate database:

    docker compose [run --rm|exec] server alembic upgrade head

Delete database:

    sudo rm c3sMembership.db

Rebuild docker images:

    COMPOSE_PROFILES=development,testing,documentation docker compose build [--no-cache]

