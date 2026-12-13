FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt ./
RUN python -m pip install --no-cache-dir -r requirements.txt
COPY weekend/ ./weekend/
RUN mkdir /data && chown 10001:10001 /data
ENV WEEKEND_DB=/data/weekend.sqlite3 PYTHONDONTWRITEBYTECODE=1
USER 10001:10001
EXPOSE 8000
CMD ["python", "-m", "uvicorn", "weekend.main:app", "--host", "0.0.0.0", "--port", "8000"]
