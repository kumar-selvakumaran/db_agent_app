FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y git curl

RUN git clone https://github.com/kumar-selvakumaran/minimal_db_agent.git

COPY . .

RUN pip install -r requirements.txt
RUN pip install -r minimal_db_agent/requirements.txt

EXPOSE 8000

CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]

