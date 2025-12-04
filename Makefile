venv:
	python -m venv .venv
	. .venv/bin/activate

install:
	pip install -r requirements.txt

run:
	streamlit run streamlit_app.py

test:
	pytest -q

docker-build:
	docker build -t ai-email-generator .

docker-run:
	docker run -p 8501:8501 -e OPENAI_API_KEY="${OPENAI_API_KEY}" ai-email-generator
