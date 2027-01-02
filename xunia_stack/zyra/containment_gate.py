import ast
from dataclasses import dataclass

@dataclass
class EvidenceRecord:
    passed: bool
    reason: str
    payload: object

class ZyraGate:
    BANNED = ("rm -rf /", "os.system(", "subprocess.Popen(")

    @staticmethod
    def verify_code(code: str) -> EvidenceRecord:
        try:
            ast.parse(code)
        except SyntaxError as e:
            return EvidenceRecord(False, f"SyntaxError:{e}", None)
        if any(b in code for b in ZyraGate.BANNED):
            return EvidenceRecord(False, "Blocked unsafe primitive", None)
        return EvidenceRecord(True, "AST+Safety passed", code)

    @staticmethod
    def verify(patch: dict) -> EvidenceRecord:
        missing = {"object_id", "links", "provenance", "output"} - set(patch)
        if missing:
            return EvidenceRecord(False, f"Missing:{missing}", None)
        return EvidenceRecord(True, "Zyra verified", patch)
