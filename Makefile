PYTHON = python3
MANAGE = $(PYTHON) manage.py

.PHONY: all
all: start

.PHONY: start
start:
	$(MANAGE) runserver

.PHONY: dev
dev:
	$(MANAGE) tailwind dev

.PHONY: makemigrations
makemigrations:
	$(MANAGE) makemigrations

.PHONY: migrate
migrate:
	$(MANAGE) migrate

.PHONY: restart_db
restart_db:
	docker compose down
	docker compose up -d

.PHONY: create_super_user
create_super_user:
	$(MANAGE) shell -c "from django.contrib.auth import get_user_model; User = get_user_model(); User.objects.filter(username='project-b-25').exists() or User.objects.create_superuser('project-b-25', '', 'DerrickStone')"

.PHONY: create_test_users
create_test_users:
	$(MANAGE) shell -c "from django.contrib.auth import get_user_model; User = get_user_model(); [(lambda u: (setattr(u, 'is_staff', True), u.save()))(User.objects.create_user(f'testuser{i}', '', f'testpassword{i}')) for i in range(1, 5) if not User.objects.filter(username=f'testuser{i}').exists()]"

.PHONY: djlint_lint
djlint_lint:
	djlint . --lint

.PHONY: djlint_check
djlint_check:
	djlint . --check

.PHONY: djlint_reformat
djlint_reformat:
	djlint . --reformat
	

.PHONY: ruff_check
ruff_check:
	ruff check .

.PHONY: ruff_reformat
ruff_reformat:
	ruff format .