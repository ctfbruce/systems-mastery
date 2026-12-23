"""Single-user loopback service. Fixed endpoints and no shell commands."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json
import os
import re
import sys
import coach, studio, evolution, reading, interviews
import traceback
import recognition, pathways, guided
import cpu_course, cpu_materials
from urllib.parse import urlsplit
from training import Course, ROOT, Problem, Conflict


FILES = {
    '/':('web/index.html','text/html'),
    '/app.js':('web/app.js','text/javascript'),
    '/practice.js':('web/practice.js','text/javascript'),
    '/forecast.js':('web/forecast.js','text/javascript'),
    '/repairs.js':('web/repairs.js','text/javascript'),
    '/home.js':('web/home.js','text/javascript'),
    '/app.css':('web/app.css','text/css'),
    '/crash/companion.js':('web/crash/companion.js','text/javascript'),
    '/crash/companion.css':('web/crash/companion.css','text/css'),
    '/crash/dialogue.json':('web/crash/dialogue.json','application/json'),
    '/crash/crash.png':('web/crash/crash.png','image/png'),
    '/crash/expressions.png':('web/crash/expressions.png','image/png'),
    '/stadium.svg':('web/stadium.svg','image/svg+xml'),
    '/bus.svg':('web/bus.svg','image/svg+xml'),
    '/ferry.svg':('web/ferry.svg','image/svg+xml'),
    '/lab.svg':('web/lab.svg','image/svg+xml'),
    '/skill-map.html':('skill-map.html','text/html'),
}


for name in ('studio.js','evolution.js','reader.js','traces.js','interview.js','extensions.css','pathways.js','pathways.css',
             'steps.js','steps.css','cpu.js','cpu.css','osv-links.js','osv.js','osv.css'):
    FILES['/'+name]=('web/'+name,'text/css' if name.endswith('.css') else 'text/javascript')


for path in (ROOT/'web/vendor').rglob('*'):
    if path.suffix in ('.js','.css','.woff2') and path.is_file() and not path.is_symlink():
        FILES['/'+str(path.relative_to(ROOT/'web'))]=(str(path.relative_to(ROOT)),{
            '.js':'text/javascript','.css':'text/css','.woff2':'font/woff2'}[path.suffix])


# Use a fixed inventory. Do not turn URLs or lesson metadata into file paths.
OSV_FILES = {
    '/osv/player.html': ('web/osv/player.html', 'text/html'),
    '/osv/player.js': ('web/osv/player.js', 'text/javascript'),
    '/osv/player.css': ('web/osv/player.css', 'text/css'),
    '/osv/assets/stage.js': ('local-content/os-visualized/stage.js', 'text/javascript'),
    '/osv/assets/stage.css': ('local-content/os-visualized/stage.css', 'text/css'),
}
OSV_LABS = {
    '/osv/lab.html': ('web/osv/lab.html', 'text/html'),
    '/osv/lab.js': ('web/osv/lab.js', 'text/javascript'),
    '/osv/lab.css': ('web/osv/lab.css', 'text/css'),
    '/osv/assets/labs.js': ('local-content/os-visualized/labs.js', 'text/javascript'),
    '/osv/assets/labs.css': ('local-content/os-visualized/labs.css', 'text/css'),
}
OSV_POLICY = ("default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
              "img-src data:; connect-src 'none'; frame-ancestors 'self'; base-uri 'none'; "
              "form-action 'none'; sandbox allow-scripts")


def _osv_path(relative):
    path = ROOT / relative
    if path.resolve(strict=True) != path or not path.is_file() or not path.stat().st_size:
        raise FileNotFoundError(relative)
    return path


def osv_index():
    """Discover an optional installation without requiring a server restart."""
    unavailable = {'available': False}
    try:
        for relative, _ in OSV_FILES.values():
            _osv_path(relative)
        manifest = _osv_path('local-content/os-visualized/lessons.json')
        lessons = json.loads(manifest.read_text(encoding='utf-8'))
    except (OSError, RuntimeError, ValueError):
        return unavailable
    if not isinstance(lessons, list) or not lessons:
        return unavailable
    seen = set()
    for item in lessons:
        if not isinstance(item, dict) or item.keys() != {'id', 'title', 'chapter', 'steps'}:
            return unavailable
        key, steps = item['id'], item['steps']
        if not isinstance(key, str) or not re.fullmatch('[a-z0-9]+(?:-[a-z0-9]+)*', key) or key in seen:
            return unavailable
        if not isinstance(steps, list) or not steps:
            return unavailable
        if not all(isinstance(s, str) and s.strip() for s in (item['title'], item['chapter'], *steps)):
            return unavailable
        seen.add(key)
    pack = {'available': True, 'lessons': lessons}
    try:
        for relative, _ in OSV_LABS.values():
            _osv_path(relative)
    except (OSError, RuntimeError):
        return pack
    return dict(pack, labs=True)


class Handler(BaseHTTPRequestHandler):
    def out(self,code,value,kind='application/json',*,policy=None):
        data=value if isinstance(value,bytes) else json.dumps(value,ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Cache-Control','no-store')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Content-Type',kind if kind in ('application/pdf','image/png') else kind+'; charset=utf-8')
        if policy is None:
            scripts="'self' 'unsafe-inline'" if self.path.split('?')[0]=='/skill-map.html' else "'self'"
            policy=f"default-src 'self'; script-src {scripts}; object-src 'none'; style-src 'self' 'unsafe-inline'; frame-ancestors 'self'; base-uri 'none'; form-action 'none'"
        self.send_header('Content-Security-Policy',policy)
        self.send_header('Content-Length',str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self,*args):
        pass

    def do_GET(self):
        self.handle_request(False)

    def do_POST(self):
        self.handle_request(True)

    def handle_request(self,post):
        host=self.headers.get('Host','')
        if host not in (f'127.0.0.1:{self.server.server_port}', f'localhost:{self.server.server_port}'):
            return self.out(403,{'message':'Use the local dashboard address.'})
        route=urlsplit(self.path).path
        try:
            if post:
                if (self.headers.get('Origin')!='http://'+host or self.headers.get('X-Mastery')!='week'
                        or self.headers.get_content_type()!='application/json'):
                    return self.out(403,{'message':'Use the local dashboard.'})
                n=int(self.headers.get('Content-Length',-1))
                if not 1<=n<=160*1024:
                    return self.out(413,{'message':'Request too large.'})
                p=json.loads(self.rfile.read(n))
                if not isinstance(p,dict):
                    raise Problem('Invalid request.')
                return self.out(200,self.action(route,p))
            if route in FILES:
                rel,mime=FILES[route]
                body=(ROOT/rel).read_bytes()
                if route=='/' and getattr(self.server,'preview',False):
                    body=body.replace(b'<body>',b'<body><div role="status" style="padding:.4rem 1rem;text-align:center;background:#fff0df;color:#123b3b">Temporary preview &middot; This work clears when the preview stops.</div>',1)
                return self.out(200,body,mime)
            if route=='/api/osv':
                return self.out(200,osv_index())
            if route in OSV_FILES or route in OSV_LABS:
                rel,mime=OSV_FILES.get(route) or OSV_LABS[route]
                try:
                    body=_osv_path(rel).read_bytes()
                except (OSError,RuntimeError):
                    return self.out(404,{'message':'Visual unavailable.'})
                return self.out(200,body,mime,policy=OSV_POLICY if mime=='text/html' else None)
            store=self.server.course
            if route=='/api/cpu':
                return self.out(200,cpu_course.index(store))
            if route.startswith('/api/cpu/'):
                _,_,_,kind,target,*extra=route.split('/')
                if kind=='page' and len(extra)==1:
                    return self.out(200,cpu_materials.page(cpu_materials.root(),target,int(extra[0])),'image/png')
                if extra:
                    raise Problem('Invalid CPU request.')
                if kind=='pdf':
                    return self.out(200,cpu_materials.pdf(cpu_materials.root(),target).read_bytes(),'application/pdf')
                if kind=='file':
                    return self.out(200,cpu_course.open_file(store,target))
                if kind=='inspect':
                    return self.out(200,cpu_course.inspect_file(target))
                if kind=='theory':
                    return self.out(200,cpu_materials.theory(cpu_materials.root(),target))
                raise Problem('Unknown CPU resource.')
            if route.startswith('/api/evolution/'):
                return self.out(200,evolution.report(store,int(route.split('/')[-1])))
            if route=='/api/interviews':
                return self.out(200,interviews.listing(store))
            if route.startswith('/api/interview/'):
                return self.out(200,interviews.get(store,route.split('/')[-1]))
            if route=='/api/library':
                return self.out(200,reading.library(store))
            if route.startswith('/api/lecture/'):
                return self.out(200,reading.article(store,route.split('/')[-1]))
            if route.startswith('/api/example/'):
                return self.out(200,reading.companion(route.split('/')[-1]))
            if route=='/api/recognition':
                return self.out(200,recognition.overview(store))
            if route=='/api/bridges':
                with store.db() as db:
                    return self.out(200,pathways.connections(db))
            if route=='/api/practice':
                return self.out(200,studio.menu(store))
            if route=='/api/steps':
                return self.out(200,guided.outline(store))
            if route.startswith('/api/draft/'):
                return self.out(200,studio.view(store,route.split('/')[-1]))
            if route=='/api/reflections':
                return self.out(200,store.reflections())
            if route=='/api/plan':
                return self.out(200,store.programme())
            if route=='/api/state':
                return self.out(200,store.state())
            if route.startswith('/api/lesson/'):
                return self.out(200,store.lesson(route.split('/')[-1]))
            if route.startswith('/api/review/'):
                return self.out(200,store.review(route.split('/')[-1]))
            if route.startswith('/api/archive/'):
                return self.out(200,store.archive(int(route.split('/')[-1])))
            if route.startswith('/api/attempt/'):
                return self.out(200,store.snapshot(int(route.split('/')[-1])))
            self.out(404,{'message':'Unknown path.'})
        except Conflict as e:
            self.out(409,{'message':str(e)})
        except Problem as e:
            self.out(400,{'message':str(e)})
        except (KeyError,ValueError,TypeError,OverflowError):
            self.out(400,{'message':'Check the request and your source encoding.'})
        except (ConnectionResetError,BrokenPipeError):
            pass
        except Exception:
            traceback.print_exc()
            self.out(500,{'message':'The local service encountered an error. See the terminal.'})

    def action(self,route,p):
        db=self.server.course
        if route=='/api/cpu':
            return cpu_course.change(db,p)
        if route=='/api/interview':
            return interviews.change(db,p)
        if route=='/api/reflect':
            return db.reflect(p)
        if route=='/api/measure':
            from runner import benchmark
            return benchmark()
        if route=='/api/reading':
            return reading.note(db,p)
        if route=='/api/prefs':
            with db.db() as conn:
                return coach.settings(conn,p)
        if route=='/api/recognition':
            return recognition.change(db,p)
        if route=='/api/begin':
            return studio.begin(db,p)
        if route=='/api/offer':
            return studio.offer(db,p.get('manual') is True)
        if route=='/api/draft':
            return studio.update(db,p)
        if route=='/api/save':
            return {'revision':db.save(p['id'],p['source'],p['revision'])}
        if route=='/api/help':
            return db.help(p['id'],p.get('solution') is True)
        if route=='/api/experiment':
            return db.try_input(p['id'],p['source'],p['revision'],p['stdin'])
        if route=='/api/grade':
            return db.attempt(p['id'],p['mode'],p.get('answer'),p.get('revision'),p.get('seconds',0))
        if route=='/api/review':
            return db.review(p['id'],p['answer'])
        if route=='/api/pace':
            db.adjust(p['day'],p['minutes'])
            return {'ok':True}
        if route=='/api/warmup':
            db.warmup(p['day'])
            return {'ok':True}
        if route=='/api/note':
            db.note(p['day'],p['body'])
            return {'ok':True}
        if route=='/api/marks':
            db.map_marks(p['marks'])
            return {'ok':True}
        raise Problem('Unknown action.')


def make_server(port=8731,home=None):
    db=Course(home=home)
    # A container listens on every interface and publishes the port on the host's loopback only.
    server=ThreadingHTTPServer((os.environ.get('MASTERY_BIND','127.0.0.1'),port),Handler)
    server.course=db
    return server


def serve(port=8731,*,preview=False):
    try:
        server=make_server(port)
        server.preview=preview
    except OSError as err:
        sys.exit(f'Could not start server ({err}). Try ./mastery serve --port 8732')
    with server:
        print(f'Systems Mastery   http://127.0.0.1:{server.server_port}/\nYour files       {server.course.home}\nCtrl+C to stop',flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
