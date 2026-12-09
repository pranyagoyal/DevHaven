# PickLocal v4 — Pickup on approval

Run `python app.py` (Windows alternative: `py app.py`). Open http://localhost:8501. No pip installs. Use two tabs, one customer and one shopkeeper, with the same server. Stop the old version first (Ctrl+C).

## Demo
1. Choose Customer, add products from one store, open cart, accept the simulated late-fee policy and request pickup. In My reservations, click Enable device alerts and allow notifications if supported.
2. Open another tab at the same address, choose Shopkeeper and select the matching store. Accept only when items are packed and ready. The order is now ready to collect; there is no second ready step or selected slot.
3. The customer tab polls every 5 seconds. An in-app alert appears; a supported browser may show a device notification if permission is granted. The reservation countdown starts at acceptance, not order placement.
4. Travel estimate = ceiling(distance in km / 4 km/h * 60), minimum 1 minute. Distance is straight-line, not road routing. The deadline adds 10 buffer minutes. Fee = ₹1 per completed late minute, simulated only. The vendor can verify the pickup code to freeze the final fee. Travel safely; no real charge is collected.
5. For testing late fees, in Seller hub > Demo clock advance time, then open Orders or Verify pickup. The demo offset is per tab: use the same offset in the customer tab by switching roles and returning, or use the same tab for the time simulation. Never reset time while testing an ongoing countdown.
6. Rejection or vendor cancellation restores stock and waives fees. Pending requests expire after 30 minutes with no fee. Accepted orders remain reserved until collection or vendor cancellation; no automatic late-order expiry in this version.

## Limitations
Fictional stores, shared demo customer, no authentication, no payments. Run locally only. Alerts use page polling, not remote push; closed tabs cannot receive new alerts. Browser permissions and secure contexts (localhost or HTTPS) are required. Mobile support varies. Uses a fresh `picklocal_v4.sqlite3` database so earlier demo bookings remain in their old file and are not migrated. Never upload databases or personal data. Test with `python -m unittest -v`.

## GitHub
Replace the existing app.py, store.py, index.html, README.md, test_store.py; add sw.js and .gitignore in the same repository directory. Commit changes. GitHub does not execute the Python backend; run locally or configure hosting separately.
