FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 DATA_DIR=/data/history WASI_HOME=/opt/wasi
ARG WASMTIME_VERSION=51.0.0
RUN test -n "$WASMTIME_VERSION" && python3 -m pip install --no-cache-dir --only-binary=:all: "wasmtime==$WASMTIME_VERSION" \
 && useradd --create-home --uid 10001 studio \
 && mkdir -p /data/history && chown studio:studio /data/history
COPY runtime/python.wasm /opt/wasi/python.wasm
COPY runtime/lib/ /opt/wasi/lib/
COPY studio.py engine.py attendance.py run.py planner.py incident.py dashboard.html ./
COPY lab/ lab/
COPY samples/ samples/
COPY docs/ docs/
USER studio
RUN python3 -c "from lab import sandbox; rows=sandbox.wasi({'test_runtime.py':'def test_runtime(): assert 1+1 == 2'},[],sandbox.Job()); assert len(rows)==1 and rows[0]['ok']"
CMD ["python3","studio.py","--port","8765"]
