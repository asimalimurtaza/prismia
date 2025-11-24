FROM python:3.11-slim

# Stop Python from buffering logs
ENV PYTHONUNBUFFERED=1

# Create working directory
WORKDIR /app

# Copy dependency list
COPY requirements.txt .

# Install dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy the entire project
COPY . .

# Expose FastAPI default port
EXPOSE 8000

# Run the app (change main:app if your entry point differs)
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
