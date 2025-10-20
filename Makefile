PYTHON = python3
MANAGE = $(PYTHON) manage.py

.PHONY: all start dev migrate

all: start

start:
	$(MANAGE) runserver

dev:
	$(MANAGE) tailwind dev

migrate:
	$(MANAGE) migrate