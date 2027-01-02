from dataclasses import dataclass
@dataclass
class EvidenceRecord:
 passed: bool; reason: str; payload: object
class ZyraGate:
 @staticmethod
 def verify(p):
  m={"object_id","links","provenance"}-set(p)
  return EvidenceRecord(not m, f"Missing:{m}" if m else "Valid", None if m else p)
