FROM python:3.12-slim
WORKDIR /opt/kwale
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py assistant_help.py dashboard_labs.py dashboard.css twin.py engineering.py forecasting.py download_data.py ./
COPY .streamlit .streamlit
COPY data data
COPY docs docs
COPY web web
EXPOSE 8501
CMD ["python", "-m", "streamlit", "run", "app.py", "--server.address=0.0.0.0", "--server.headless=true"]
