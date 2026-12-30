# Sonoxo Toolbox

From the repository root run `python3 workers/toolbox.py` with Python 3.10 or newer. Use the public business email that should receive quotes. Press Enter for an unlinked preview. The HTML opens locally. Regenerate with the email each time or set TOOLBOX_EMAIL. Share only store.html with customers or place it on your static site. The request button opens the customer's email composer. No hosting, payment collection or outreach starts automatically.

## First sale

1. Run `python3 workers/toolbox.py sample` for a fictional customer example. It creates no billing records. The report accepts positive USD sales only, up to 100,000 lines, with exactly the columns date,product,amount. Use YYYY-MM-DD. Request aggregate entries without customer identifiers.
2. Agree on the deliverable, USD price, turnaround and any applicable taxes or refunds with the buyer. Check that $Sonoxo is your intended business recipient and is eligible for the sale. Processor charges may apply. Never use a screenshot alone as evidence of payment.
3. Run the following commands separately when appropriate. Replace every placeholder. The first creates an invoice. Review and share that specific HTML file with the buyer. The Cash App link opens a profile. The buyer enters the amount and reference. Independently match the transaction, invoice and exact amount in your own Cash App activity before recording the receipt. The program prompts privately for a unique transaction reference.
   
```bash
python3 workers/toolbox.py invoice report "CLIENT" "AGREED SCOPE" "PRICE" --agreed-and-tag-verified
python3 workers/toolbox.py receipt INVOICE_ID --confirmed-in-cashapp
python3 workers/toolbox.py deliver INVOICE_ID sales.csv
python3 workers/toolbox.py status
```

4. Review and privately deliver the resulting sales HTML. The other service codes automation, world, review and studio require human delivery. Change OFFERS in workers/toolbox.py to extend the catalog. Re-running deliver replaces the generated report for that invoice.

## Local swarm and feedback

Run `python3 workers/toolbox.py leads leads.json` with an authorized JSON array such as
`[{"organization":"Example Studio","pain":"monthly sales analytics","channel":"inbound"}]`.
The existing RevenueSwarm deduplicates and runs six stages with at most two local workers and a deterministic rule set. No model subscription required. The feedback rule uses manually recorded gross receipts to break equal keyword match scores. It never changes pricing, contacts leads or trains weights. Review drafts.json locally. Unmatched leads are held.

Files under ~/.local/share/sonoxo-toolbox are private. Keep the directory off public hosting. It contains plaintext client data and receipt references. Back it up securely. The default database is separate from legacy billing. Set SONOXO_BILLING_DB to the absolute path of an existing Sonoxo ledger to share records. Status separates pending invoices from manually confirmed gross receipts. It does not reconcile fees, disputes, reversals, refunds or profit. There is no game currency bridge.

Run `python3 -m unittest discover -s workers -p test_toolbox.py` for isolated tests.
