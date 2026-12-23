import json, unittest, threading, io, contextlib
from unittest.mock import patch
from http.server import BaseHTTPRequestHandler, HTTPServer
import skydive_observe as s

KEY=b"x"*32

class BridgeTests(unittest.TestCase):
    def test_demo_and_redaction(self):
        raw=s.demo()
        raw["nodes"][0]["Host"]="private-host"
        raw["nodes"][0]["Metadata"]["IPV4"]=["192.0.2.5/24"]
        raw["nodes"][0]["Metadata"]["Name"]="secret name"
        raw["nodes"][0]["FutureField"]="secret payload"
        result=s.normalize(raw,KEY,"SYNTHETIC",250)
        encoded=json.dumps(result)
        for item in ("private-host","192.0.2.5","secret name","secret payload","demo-host","FutureField"):
            self.assertNotIn(item,encoded)
        self.assertEqual(result["summary"]["node_count"],3)
        self.assertEqual(result["unrecognized_fields"]["nodes"]["count"],1)
        self.assertTrue(s.checked_snapshot(result))
    def test_diff_and_integrity(self):
        raw=s.demo(); a=s.normalize(raw,KEY,"SYNTHETIC",250)
        raw["nodes"].append({"ID":"new","Metadata":{"Type":"bridge"},"Unfamiliar":1})
        b=s.normalize(raw,KEY,"SYNTHETIC",250)
        d=s.compare(a,b); self.assertEqual(d["comparison"]["nodes"]["newly_observed"],1)
        self.assertTrue(d["schema_drift"]); self.assertEqual(d["authority"],"NO_AUTOMATIC_ACTION")
        b["nodes"][0]["kind"]="other"
        with self.assertRaises(s.Refused): s.compare(a,b)
    def test_bounds_and_missing_edges(self):
        raw=s.demo(); raw["nodes"].pop()
        a=s.normalize(raw,KEY,"SYNTHETIC",2)
        self.assertEqual(a["omitted_edges"],1); self.assertTrue(a["possibly_truncated"]["nodes"])
        raw["nodes"].append(raw["nodes"][0])
        with self.assertRaises(s.Refused): s.normalize(raw,KEY,"SYNTHETIC",250)
    def test_policy(self):
        for url in ("http://example.com:8082","http://127.0.0.1:8082/api","http://user:pw@127.0.0.1:8082","http://127.0.0.1:8082?x=x"):
            with self.assertRaises(s.Refused): s.loopback_base(url)
        with self.assertRaises(s.Refused): s.query("http://127.0.0.1:8082","capture",1)
        with self.assertRaises(s.Refused): s.main(["observe","--analyzer","http://127.0.0.1:8082","--scope","local-test"])
    def test_http_only_known_read_queries(self):
        calls=[]
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*args): pass
            def do_POST(self):
                calls.append((self.path,json.loads(self.rfile.read(int(self.headers["Content-Length"])))))
                self.send_response(200); self.end_headers(); self.wfile.write(json.dumps(s.demo()["nodes"]).encode())
        with HTTPServer(("127.0.0.1",0),Handler) as srv:
            t=threading.Thread(target=srv.serve_forever,daemon=True); t.start()
            try: self.assertEqual(len(s.query(f"http://127.0.0.1:{srv.server_port}","nodes",10)),3)
            finally: srv.shutdown(); t.join()
        self.assertEqual(calls,[("/api/topology",{"GremlinQuery":"G.V().Limit(10)"})])
    def test_watch_is_bounded_and_reports_changes(self):
        argv=["observe","--analyzer","http://127.0.0.1:8082","--scope","owned-test","--authorized","--cycles","2","--interval","5"]
        with patch.dict("os.environ",{"XUNIA_SKYDIVE_KEY":KEY.hex()}), patch.object(s,"query",side_effect=lambda _,kind,limit:s.demo()[kind]) as queries, patch.object(s.time,"sleep") as sleep, contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(s.main(argv),0)
        rows=[json.loads(line) for line in output.getvalue().splitlines()]
        self.assertEqual(len(rows),2); self.assertEqual(queries.call_count,4)
        self.assertIsNone(rows[0]["change"]); self.assertEqual(rows[1]["change"]["authority"],"NO_AUTOMATIC_ACTION")
        sleep.assert_called_once_with(5)
    def test_redirect_refused(self):
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*args): pass
            def do_POST(self):
                self.send_response(302); self.send_header("Location","http://127.0.0.1:1/other"); self.end_headers()
        with HTTPServer(("127.0.0.1",0),Handler) as srv:
            t=threading.Thread(target=srv.serve_forever,daemon=True); t.start()
            try:
                with self.assertRaises(s.Refused): s.query(f"http://127.0.0.1:{srv.server_port}","nodes",10)
            finally: srv.shutdown(); t.join()

if __name__=="__main__": unittest.main()
