FROM scorenexus.isbank:9443/ai-ubi-base-images/ai-ubi8-python312:latest

USER root
WORKDIR /home

# requirements.txt dosyasını kendi klasöründen kopyalıyoruz
COPY worker_a/requirements.txt /requirements.txt

ENV CELERY_BROKER_URL=redis://redis:6379/0
ENV CELERY_RESULT_BACKEND=redis://redis:6379/0

RUN python3 -m pip install --upgrade pip
RUN python3 -m pip install -r /requirements.txt -i https://scorenexus.isbank/repository/pypi-proxy/simple

# Projenin geri kalanını kopyalıyoruz
COPY . /home

RUN id -u app &>/dev/null || useradd -ms /bin/bash app

USER app
WORKDIR /home

CMD ["celery", "-A", "mini_project", "worker", "-Q", "queue_a", "--loglevel=info"]