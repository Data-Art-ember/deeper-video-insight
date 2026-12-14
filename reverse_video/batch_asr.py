"""One lazy, isolated CPU model per batch. Only one request can be in flight."""
import multiprocessing
import os
import signal
import resource
import sys
import traceback
from contextlib import redirect_stderr
from functools import lru_cache
from .asr import load_model, transcribe


def serve(pipe):
    try:
        _serve(pipe)
    except KeyboardInterrupt:
        return


def _serve(pipe):
    load = lru_cache(maxsize=1)(load_model)
    with pipe:
        while True:
            try:
                request = pipe.recv()
            except EOFError:
                return
            if request is None:
                return
            audio, language, log_path = request
            try:
                with log_path.open('w') as log, redirect_stderr(log):
                    reused = bool(load.cache_info().currsize)
                    result = transcribe(audio, language, load)
                    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
                    print(dict(peak_rss_bytes=rss * (1 if sys.platform == 'darwin' else 1024),
                               rss_scope='batch', model_reused=reused), file=log)
            except Exception:
                pipe.send((None, traceback.format_exc()))
                return
            pipe.send((result, None))


class BatchASR:
    process = None

    def __call__(self, audio, language, log_path):
        if self.process is None:
            ctx = multiprocessing.get_context('spawn')
            self.pipe, child = ctx.Pipe()
            process = ctx.Process(target=serve, args=(child,), daemon=True)
            process.start()
            self.process = process
            child.close()
        try:
            self.pipe.send((audio, language, log_path))
            result, error = self.pipe.recv()
            if error:
                raise RuntimeError(error)
            return result
        except BaseException:
            self.close(abort=True)
            raise

    def close(self, abort=False):
        if self.process is None:
            return
        if abort:
            try:
                os.kill(self.process.pid, signal.SIGINT)
            except ProcessLookupError:
                pass
        else:
            try:
                self.pipe.send(None)
            except OSError:
                pass
        self.pipe.close()
        self.process.join(timeout=5)
        if self.process.is_alive():
            self.process.terminate()
            self.process.join()
        self.process.close()
        self.process = None
