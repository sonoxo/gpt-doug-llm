# NQ Global v0.2 — compliance evidence register

Status: experimental research, not certified or approved for production. 2026-12-13.

## Language and scope
12 explicitly selectable language packs with four fixed quantum concepts, localized notices, Unicode NFC and case-folding. BCP 47 tags for supported packs; no claim of full BCP 47 negotiation or general translation. Control and format characters, oversized and unmatched input rejected. No automatic detection or jurisdiction inference from language. English JSON field names remain stable for ontology integration. Native-speaker review and representative multilingual accessibility/equity testing are outstanding.

## Controls
Local-only Python circuit simulator, no network/tool calls, credentials, physical hardware or paid API. No application persistence of raw user input; terminal history/scrollback or redirected output are outside this guarantee. Per-request output includes policy version, language, UTC timestamp, simulation disclosure, decision, and measured latency. No persistent or tamper-evident audit log. N/Q cannot authorize external actions. XUNIA integration is a proposed consumer of the structured metadata, not connected by this change.

## References and gaps
- IETF BCP 47: https://www.rfc-editor.org/info/bcp47/ — language identifiers.
- Unicode normalization: https://www.unicode.org/reports/tr15/ — normalization reference.
- NIST AI RMF: https://www.nist.gov/itl/ai-risk-management-framework — voluntary risk management; govern/map/measure/manage evidence still needed.
- EU AI Act Article 50: https://ai-act-service-desk.ec.europa.eu/en/ai-act/article-50 — simulation notice contributes to transparency, but applicability, content marking, accessibility, and additional obligations require separate review.
- Privacy: local processing and minimized retention are design choices, not proof of GDPR or other national-law compliance. Assess deployment role, data flows, retention, legal basis, rights, security, and applicable jurisdictions before release.

## Verification
Run `python3 experiments/nq_global.py --self-test`. Includes existing circuit tests and 192 multilingual checks (144 recognized forms and 48 rejected inputs). This is a test definition, not evidence that tests passed. No independent legal, security, language, or accessibility audit has occurred. Do not deploy on the basis of this document alone.
