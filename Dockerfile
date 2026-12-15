FROM python:3.12
WORKDIR /app
RUN pip install pdm
COPY pyproject.toml pdm.lock ./
COPY . .
RUN pdm install --prod
CMD ["pdm", "run", "python", "-m", "user_backend"]
