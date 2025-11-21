.PHONY: help setup start stop restart clean test generate-data setup-es logs

help:
	@echo "PhishNChips - Distributed Phishing Intelligence Platform"
	@echo ""
	@echo "Available commands:"
	@echo "  make setup          - Initial setup (install dependencies)"
	@echo "  make start          - Start all services (Elasticsearch, Kibana, API)"
	@echo "  make stop           - Stop all services"
	@echo "  make restart        - Restart all services"
	@echo "  make clean          - Clean up volumes and containers"
	@echo "  make logs           - View logs from all services"
	@echo "  make setup-es       - Setup Elasticsearch indices and templates"
	@echo "  make generate-data  - Generate and load test data"
	@echo "  make test-fault     - Run fault tolerance tests"
	@echo "  make test-scale     - Run scalability tests"
	@echo "  make icons          - Generate browser extension icons"
	@echo ""

setup:
	@echo "Installing Python dependencies..."
	pip install -r backend/requirements.txt
	pip install requests Pillow
	@echo "Setup complete!"

start:
	@echo "Starting PhishNChips cluster..."
	docker-compose up -d
	@echo "Waiting for services to be ready..."
	@sleep 20
	@echo "Services started!"
	@echo "Elasticsearch: http://localhost:9200"
	@echo "Kibana: http://localhost:5601"
	@echo "API: http://localhost:8000"

stop:
	@echo "Stopping PhishNChips cluster..."
	docker-compose down

restart: stop start

clean:
	@echo "Cleaning up containers and volumes..."
	docker-compose down -v
	@echo "Cleanup complete!"

logs:
	docker-compose logs -f

setup-es:
	@echo "Setting up Elasticsearch..."
	python3 scripts/setup_elasticsearch.py --template config/elasticsearch_template.json
	@echo "Elasticsearch setup complete!"

generate-data:
	@echo "Generating test data..."
	python3 scripts/generate_data.py --count 1000 --send --balanced
	@echo "Data generation complete!"

test-fault:
	@echo "Running fault tolerance tests..."
	python3 scripts/test_fault_tolerance.py

test-scale:
	@echo "Running scalability tests..."
	python3 scripts/test_scalability.py

icons:
	@echo "Generating browser extension icons..."
	python3 scripts/generate_icons.py
	@echo "Icons generated!"

status:
	@echo "Cluster Status:"
	@curl -s http://localhost:8000/cluster/health | python3 -m json.tool

quick-start: start setup-es generate-data
	@echo ""
	@echo "Quick start complete!"
	@echo "Access Kibana at http://localhost:5601"
	@echo "API docs at http://localhost:8000/docs"

