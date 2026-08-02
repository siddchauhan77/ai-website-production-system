#!/usr/bin/env python3
import argparse
import json
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from lead_store import save_lead


class Handler(SimpleHTTPRequestHandler):
    leads_path = Path("runtime/leads.jsonl")

    def do_POST(self):
        if self.path != "/api/leads":
            self.send_error(404)
            return
        try:
            length = int(self.headers.get("content-length", "0"))
            payload = json.loads(self.rfile.read(length))
            record, created = save_lead(self.leads_path, payload)
            body = json.dumps({"created": created, "lead_id": record["idempotency_key"]}).encode()
            self.send_response(201 if created else 200)
            self.send_header("content-type", "application/json")
            self.send_header("content-length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        except (ValueError, json.JSONDecodeError) as exc:
            self.send_error(400, str(exc))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dist", type=Path, default=Path("dist"))
    parser.add_argument("--port", type=int, default=8080)
    args = parser.parse_args()
    Handler.directory = str(args.dist.resolve())
    server = ThreadingHTTPServer(("127.0.0.1", args.port), lambda *a, **kw: Handler(*a, directory=Handler.directory, **kw))
    print(f"Preview: http://127.0.0.1:{args.port}")
    server.serve_forever()


if __name__ == "__main__":
    main()

