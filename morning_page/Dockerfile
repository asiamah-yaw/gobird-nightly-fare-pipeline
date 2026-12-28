FROM python:3.12-slim
RUN pip install --no-cache-dir streamlit==1.69.0 pandas==3.1.2 psycopg2-binary==2.9.13
COPY app.py /app/app.py
USER nobody
ENV HOME=/tmp STREAMLIT_BROWSER_GATHER_USAGE_STATS=false STREAMLIT_CLIENT_TOOLBAR_MODE=minimal
CMD ["streamlit", "run", "/app/app.py", "--server.port=8501", "--server.headless=true"]
