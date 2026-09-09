"""Loopback-only, single-job editor backend for the reduced supported model.

This does not claim full-mechanism R38 completion. No shell commands, arbitrary
file names, remote binding, overwrites or physical hardware interfaces.
"""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
import json
from pathlib import Path
import secrets
import threading
from urllib.parse import urlsplit
from . import e02_engineering_inputs as inputs
from .measurement_record import unique_object

ROOT=Path(__file__).resolve().parents[2]


def validate_request(raw):
    if not isinstance(raw,bytes) or len(raw)>65536: raise ValueError('Request must fit 64 KiB')
    doc=json.loads(raw,object_pairs_hook=unique_object)
    if not isinstance(doc,dict) or set(doc)!={'config'}: raise ValueError('Expected config only')
    return inputs.validate(doc['config'])


def solve(config,folder):
    from simulation.scripts.run_e04_campaign import run_case
    from simulation.scripts.audit_e_series import accept
    from simulation.scripts.run_regression import manifest
    from .r24_control import ControlWorld
    before=manifest()
    d,x,eyes,_=inputs.p.prepare_reference(inputs.p.load_inputs(inputs.p.ROOT/'scenarios/stage_12a1_shared_timeline.json'))
    row=run_case(d,x,eyes,config,'custom','none',None,.0005,ControlWorld)
    row['acceptance']=accept(row)
    folder.mkdir(parents=True,exist_ok=False)
    (folder/'custom.json').write_text(json.dumps(row,indent=2,allow_nan=False))
    report=dict(rows=[{k:v for k,v in row.items() if k not in ('frames','samples')}],source_manifest=before,
                sources_unchanged=before==manifest(),hardware_predictive=False,
                scope='Reduced supported ascent only; not launch/harness/full-system acceptance')
    (folder/'summary.json').write_text(json.dumps(report,indent=2,allow_nan=False))
    if not report['sources_unchanged']: raise ValueError('Source changed during calculation; result not accepted')
    return dict(acceptance=row['acceptance'],failure=row['failure'])


class Jobs:
    def __init__(self,results,runner=solve):
        self.results=Path(results);self.runner=runner;self.lock=threading.Lock()
        self.pool=ThreadPoolExecutor(max_workers=1);self.jobs={};self.active=False
    def submit(self,config):
        config=inputs.validate(config)
        with self.lock:
            if self.active: raise ValueError('A simulation is already running')
            if len(self.jobs)>=20: raise ValueError('Session limit reached; restart server before new simulations')
            key='explore-'+secrets.token_hex(8)
            self.jobs[key]=dict(id=key,status='running');self.active=True
        self.pool.submit(self._run,key,deepcopy(config));return key
    def _run(self,key,config):
        try:
            result=self.runner(config,self.results/key)
            status=dict(id=key,status='completed',**result)
        except Exception as ex:status=dict(id=key,status='failed',error=type(ex).__name__+': '+str(ex))
        with self.lock:self.jobs[key]=status;self.active=False
    def get(self,key):
        with self.lock:
            if key not in self.jobs: raise KeyError('Unknown job')
            return deepcopy(self.jobs[key])
    def close(self):self.pool.shutdown(wait=True)


class Server(ThreadingHTTPServer):
    def __init__(self,port=8767,*,root=ROOT,jobs=None):
        self.root=Path(root).resolve();self.jobs=jobs or Jobs(self.root/'results');self.token=secrets.token_urlsafe(32)
        super().__init__(('127.0.0.1',port),Handler)
    def server_close(self):
        super().server_close();self.jobs.close()


class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*args,**kw):super().__init__(*args,directory=str(args[2].root),**kw)
    def log_message(self,*args):pass
    def allowed_host(self):
        port=self.server.server_port
        return self.headers.get('Host') in (f'127.0.0.1:{port}',f'localhost:{port}')
    def respond(self,status,doc):
        data=json.dumps(doc,allow_nan=False).encode();self.send_response(status)
        self.send_header('Content-Type','application/json');self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff');self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
    def do_GET(self):
        if not self.allowed_host():self.respond(403,dict(error='Invalid loopback host'));return
        path=urlsplit(self.path).path
        if path=='/api/config':
            config=json.loads((self.server.root/'scenarios/e02_supported_reference.json').read_text())
            self.respond(200,dict(config=config,token=self.server.token,scope='Reduced supported ascent only'));return
        if path.startswith('/api/jobs/'):
            try:self.respond(200,self.server.jobs.get(path.removeprefix('/api/jobs/')))
            except KeyError:self.respond(404,dict(error='Unknown job'))
            return
        if path=='/':self.path='/viewer/explorer.html';path=self.path
        resolved=Path(self.translate_path(path)).resolve()
        roots=(self.server.root/'viewer',self.server.root/'results')
        if not any(resolved.is_relative_to(r) for r in roots) or not resolved.is_file() or resolved.suffix not in ('.html','.json','.png','.js','.css'):
            self.respond(404,dict(error='Not served'));return
        super().do_GET()
    def do_POST(self):
        if not self.allowed_host() or self.headers.get('X-ODM-Token')!=self.server.token:
            self.respond(403,dict(error='Invalid local session'));return
        origin=self.headers.get('Origin')
        if origin is not None and origin not in (f'http://127.0.0.1:{self.server.server_port}',f'http://localhost:{self.server.server_port}'):
            self.respond(403,dict(error='Cross-origin request rejected'));return
        if self.path!='/api/jobs':self.respond(404,dict(error='Unknown endpoint'));return
        try:
            length=int(self.headers.get('Content-Length','0'))
            if not 0<length<=65536:raise ValueError('Request must fit 64 KiB')
            config=validate_request(self.rfile.read(length));key=self.server.jobs.submit(config)
            self.respond(202,dict(id=key,status='running'))
        except (ValueError,TypeError) as ex:self.respond(400,dict(error=str(ex)))
    def do_HEAD(self):self.respond(405,dict(error='HEAD not supported'))


def main():
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--port',type=int,default=8767);a=p.parse_args()
    with Server(a.port) as server:
        print(f'Open http://127.0.0.1:{server.server_port}/ — reduced supported model only',flush=True)
        try:server.serve_forever()
        except KeyboardInterrupt:pass

if __name__=='__main__':main()
