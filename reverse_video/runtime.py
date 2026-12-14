"""Timed checkpoints, model/code identity and exclusive output access."""
import ast
import hashlib
import subprocess
import sys
import time
from pathlib import Path
from .io import read, write
from .paths import ROOT
from .cache import key,valid,save,file_digest


class Runner:
    def __init__(self, folder, loader=None):
        self.loader = loader
        self.folder = folder
        self.path = folder/'timings.json'
        self.timings = {k:v for k,v in read(self.path).items() if k!='diarization'} if self.path.exists() else {}

    def run(self, name, target, operation, inputs=None):
        write(self.folder/'active_stage.json',{'stage':name})
        receipt=self.folder/(name+'.cache.json')
        expected=key(name,inputs)
        if valid(receipt,target,expected):
            result=read(target)
            return result
        start = time.perf_counter()
        try:
            value = operation()
            write(target, value)
            save(receipt,target,expected)
            self.timings[name] = {'seconds':time.perf_counter()-start, 'status':'complete'}
        except Exception as exc:
            self.timings[name] = {'seconds':time.perf_counter()-start, 'status':'failed', 'error':str(exc)}
            raise
        finally:
            write(self.path,self.timings)
        return value

    def model(self, name, stage, source, target, *extra):
        def invoke():
            print(f'Running {name}...',flush=True)
            if stage == 'asr' and self.loader is not None:
                return self.loader(source, extra[1], self.folder/(name+'.log'))
            temp = self.folder/(name+'_worker.json')
            with (self.folder/(name+'.log')).open('w') as log:
                subprocess.run([sys.executable,'-m','reverse_video.worker',stage,str(source),str(temp),*extra],
                               check=True,stdout=log,stderr=subprocess.STDOUT)
            result = read(temp); temp.unlink()
            return result
        inputs = model_inputs(stage, file_digest(source), extra)
        result = self.run(name, target, invoke, inputs=inputs)
        log=self.folder/(name+'.log')
        if log.exists() and name in self.timings:
            last=log.read_text().strip().split('\n')[-1]
            if last.startswith("{'peak_rss_bytes':"):
                self.timings[name].update(ast.literal_eval(last))
                write(self.path,self.timings)
        return result


def model_inputs(stage, source_hash, extra):
    from .paths import ASR
    roots={'asr':ASR,'separate':ROOT/'models/separator'}
    root=roots[stage]
    files=[root] if root.is_file() else sorted(f for f in root.rglob('*') if f.is_file() and '.cache' not in f.parts)
    weights={str(f):[f.stat().st_size,f.stat().st_mtime_ns] for f in files}
    return dict(source=source_hash, args=extra, weights=weights,
                worker=file_digest(ROOT/'reverse_video/worker.py'),
                dependencies=file_digest(ROOT/'requirements.lock.txt'))
