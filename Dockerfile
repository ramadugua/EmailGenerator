FROM python:3.11-slim

# Create app directory
WORKDIR /app

# Install system dependencies for some packages
RUN apt-get update \
    && apt-get install -y --no-install-recommends gcc build-essential git curl \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for caching
COPY requirements.txt /app/requirements.txt
RUN pip install --upgrade pip
RUN pip install --no-cache-dir -r /app/requirements.txt

# Copy source
COPY . /app

# Non-root user
RUN useradd --create-home appuser && chown -R appuser /app
USER appuser

EXPOSE 8501

# Streamlit runtime flags can be set via environment variables
ENV STREAMLIT_SERVER_RUN_ON_SAVE=true
ENV PYTHONUNBUFFERED=1

CMD ["streamlit", "run", "streamlit_app.py", "--server.port", "8501", "--server.address", "0.0.0.0"]
