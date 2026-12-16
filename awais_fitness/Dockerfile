FROM node:24-slim AS assets
WORKDIR /src
COPY package*.json ./
RUN npm ci --no-fund --no-audit
COPY templates templates
COPY app.js style.css vendor.cjs ./
RUN npm run build

FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt gunicorn && useradd --system fitness
COPY apps apps
COPY config config
COPY templates templates
COPY manage.py .
COPY --from=assets /src/static static
RUN SECRET_KEY=build-only python manage.py collectstatic --noinput
USER fitness
EXPOSE 8000
CMD ["gunicorn","--bind","0.0.0.0:8000","--workers","2","--threads","4","config.wsgi:application"]
