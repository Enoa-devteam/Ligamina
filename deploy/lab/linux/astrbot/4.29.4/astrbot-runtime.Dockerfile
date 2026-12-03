# Independent AstrBot 4.29.4 profile; the 4.29.1 runtime/locks are not modified.
ARG BASE_IMAGE=ligamina-tool04-runtime@sha256:9c1280e40a0bfa7fb2a7135a58316624a9999ad5333ad66938eb363f7213b6b5
FROM ${BASE_IMAGE}
USER 0:0
COPY deploy/lab/linux/astrbot/4.29.4/requirements.lock.txt /opt/astrbot/requirements.lock.txt
RUN python -m venv /opt/astrbot/venv \
    && /opt/astrbot/venv/bin/pip install --no-cache-dir --require-hashes --no-deps \
         -r /opt/astrbot/requirements.lock.txt \
    && /opt/astrbot/venv/bin/python -c "import importlib.metadata as m; assert m.version('astrbot') == '4.29.4'" \
    && chown -R 10001:10001 /opt/astrbot
USER 10001:10001
