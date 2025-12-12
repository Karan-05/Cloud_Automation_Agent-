.PHONY: dev stop logs test-backend test-frontend

dev:
	docker compose up --build

stop:
	docker compose down

logs:
	docker compose logs -f

test-backend:
	docker compose run --rm backend pytest tests/test_api.py::TestTaskManagementAPI -q && \
	docker compose run --rm backend pytest tests/test_smoke_flow.py -q

test-frontend:
	docker compose run --rm frontend npm test
