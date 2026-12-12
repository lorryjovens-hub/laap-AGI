import argparse,json
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from .models import BodyManifest,LifeProcess
from .runtime import CognitiveRuntime
life=LifeProcess("life-local","identity-local",memory_namespace="life-local")
runtime=CognitiveRuntime(life)
class Handler(BaseHTTPRequestHandler):
    def _send(self,code,payload):
        raw=json.dumps(payload,ensure_ascii=False).encode(); self.send_response(code); self.send_header("Content-Type","application/json"); self.send_header("Content-Length",str(len(raw))); self.end_headers(); self.wfile.write(raw)
    def do_GET(self):
        if self.path=="/health": return self._send(200,{"status":"ok","service":"laapd","version":"0.1.0"})
        if self.path=="/v1/world": return self._send(200,runtime.world.snapshot())
        if self.path=="/v1/bodies": return self._send(200,[{"body_id":b.body_id,"name":b.name,"body_class":b.body_class,"capabilities":b.capabilities,"sensors":b.sensors,"actuators":b.actuators,"compute":b.compute} for b in runtime.bodies.list()])
        return self._send(404,{"error":"not_found"})
    def do_POST(self):
        n=int(self.headers.get("Content-Length","0")); body=json.loads(self.rfile.read(n) or b"{}")
        if self.path=="/v1/life/start":
            if runtime.life.state.value=="BOOTSTRAP": runtime.start()
            return self._send(200,{"life_id":runtime.life.life_id,"state":runtime.life.state.value})
        if self.path=="/v1/bodies/register":
            b=BodyManifest(**body); runtime.bind_body(b); return self._send(201,{"body_id":b.body_id})
        if self.path=="/v1/events":
            e=runtime.emit(body["event_type"],body.get("source","body"),body.get("payload",{})); return self._send(202,e.to_dict())
        return self._send(404,{"error":"not_found"})
    def log_message(self,*args): pass
def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--host",default="0.0.0.0"); ap.add_argument("--port",type=int,default=8787); a=ap.parse_args(); ThreadingHTTPServer((a.host,a.port),Handler).serve_forever()
if __name__=="__main__": main()
