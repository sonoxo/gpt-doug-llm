import copy,json,unittest
from pathlib import Path
from family import validate,ceremony,dialogue,canonical
import hashlib
class FamilyTests(unittest.TestCase):
    def setUp(self): self.d=json.loads(Path(__file__).with_name("family.json").read_text())
    def test_graph(self): self.assertEqual(len(validate(self.d)),4)
    def test_chain(self):
        a=ceremony(self.d);self.assertEqual(a,ceremony(self.d));p="0"*64
        for item in a:
            self.assertEqual(item["previous_sha256"],p)
            item=dict(item);p=item.pop("sha256");self.assertEqual(p,hashlib.sha256(canonical(item)).hexdigest())
    def test_permissions(self):
        x=copy.deepcopy(self.d);x["members"][2]["permissions"]=["admin"]
        with self.assertRaises(ValueError):validate(x)
    def test_replication(self):
        x=copy.deepcopy(self.d);x["policy"]["autonomous_replication"]=True
        with self.assertRaises(ValueError):validate(x)
    def test_lineage(self):
        x=copy.deepcopy(self.d);x["members"][2]["parents"]=["lyra-doug","zyra"]
        with self.assertRaises(ValueError):validate(x)
    def test_dialogue(self):
        calls=[]
        def fake(path,body=None):
            calls.append((path,body))
            if path=="/api/tags":return {"models":[{"name":"one:1"},{"name":"two:1"}]}
            return {"message":{"content":"Fictional response"}}
        m={"gpt-doug":"one:1","zyra":"two:1","lyra-doug":"two:1","orion-doug":"one:1"}
        self.assertEqual(len(dialogue(self.d,m,"Welcome to the family",fake)),4)
        self.assertEqual(len(calls),5);self.assertTrue(all(b["stream"] is False and "tools" not in b for p,b in calls[1:]))
        m["zyra"]="cloud:1"
        with self.assertRaises(ValueError):dialogue(self.d,m,"test",fake)
    def test_same_parent_rejected(self):
        with self.assertRaises(ValueError):dialogue(self.d,{i:"one" for i in validate(self.d)},"test",lambda *a: self.fail("No API calls"))
if __name__=="__main__":unittest.main()
