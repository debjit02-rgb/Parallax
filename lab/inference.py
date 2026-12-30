"""Bounded local inference. Never propagate model text or stderr in diagnostics."""
import json
import os
from pathlib import Path
import re
import threading
import time

from . import sandbox

_slot = threading.BoundedSemaphore(1)


class InferenceFailure(RuntimeError):
    pass


def generate(prompt, shape, job):
    path = Path(os.getenv('GGUF_PATH', ''))
    if not path.is_file():
        raise ValueError('Set GGUF_PATH to a trusted local model')
    job = job or sandbox.Job()
    started = time.monotonic()
    while not _slot.acquire(timeout=.2):
        job.check()
    acquired = time.monotonic()
    event = dict(phase='plan' if 'ideas' in shape['properties'] else 'edit',
                 queue_ms=round((acquired-started)*1000), status='failed')
    try:
        job.check()
        env = {k: os.environ[k] for k in ('PATH','HOME','GGUF_COMPACT') if k in os.environ}
        timeout = max(10,min(180,int(os.getenv('GGUF_TIMEOUT','120'))))
        try:
            output = sandbox.process(['node', str(Path(__file__).with_name('local_model.mjs')),str(path.resolve())],
                json.dumps(dict(prompt=prompt,shape=shape)),timeout,job,env)
        except TimeoutError:
            job.check()
            raise InferenceFailure('GGUF deadline exceeded') from None
        except (RuntimeError,OSError,ValueError) as exc:
            tag = re.search(r'PX_STAGE=(load|context|grammar|decode|parse|capacity)',str(exc))
            reason = tag[1] if tag else 'process'
            raise InferenceFailure('GGUF failure during '+reason) from None
        try:
            payload = json.loads(output.rsplit('RESPONSE=',1)[1].splitlines()[0])
            data = payload['data']
            if not isinstance(data,dict) or set(data)!=set(shape['required']):
                raise ValueError()
            for key in ('rss_kib','context','input_tokens'):
                if type(payload.get(key)) is int:event[key]=payload[key]
        except (IndexError,TypeError,KeyError,ValueError):
            raise InferenceFailure('Invalid GGUF structured response') from None
        event['status']='decoded'
        return data
    except InferenceFailure as exc:
        event['reason']=str(exc)
        raise
    finally:
        _slot.release()
        event['ms']=round((time.monotonic()-acquired)*1000)
        with job.lock:job.inference.append(event)
